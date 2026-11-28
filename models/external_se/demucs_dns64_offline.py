"""
Standalone Offline Demucs DNS64 Architecture for Reproducible Speech Enhancement Evaluation (Finding H01)
=========================================================================================================
Eliminates any dependency on external `~/.cache/torch/hub/facebookresearch_denoiser_main`
directories so that `scripts/test_speech_enhancement_attack.py` loads `meta_denoiser_dns64_state.pt`
100% offline directly from the packaged repository (`models/external_se/`).

Reference architecture:
Defossez et al., "Real Time Speech Enhancement in the Waveform Domain", Interspeech 2020
(Meta Research / facebookresearch/denoiser, `dns64` configuration: hidden=64, depth=5,
kernel_size=8, stride=4, causal=True, resample=4, growth=2, normalize=True, glu=True).
"""

import math
import torch as th
from torch import nn
from torch.nn import functional as F


def sinc(t: th.Tensor) -> th.Tensor:
    return th.where(t == 0, th.tensor(1.0, device=t.device, dtype=t.dtype), th.sin(t) / t)


def kernel_upsample2(zeros: int = 56) -> th.Tensor:
    win = th.hann_window(4 * zeros + 1, periodic=False)
    winodd = win[1::2]
    t = th.linspace(-zeros + 0.5, zeros - 0.5, 2 * zeros) * math.pi
    return (sinc(t) * winodd).view(1, 1, -1)


def upsample2(x: th.Tensor, zeros: int = 56) -> th.Tensor:
    *other, time_len = x.shape
    kernel = kernel_upsample2(zeros).to(x)
    out = F.conv1d(x.view(-1, 1, time_len), kernel, padding=zeros)[..., 1:].view(*other, time_len)
    y = th.stack([x, out], dim=-1)
    return y.view(*other, -1)


def kernel_downsample2(zeros: int = 56) -> th.Tensor:
    win = th.hann_window(4 * zeros + 1, periodic=False)
    winodd = win[1::2]
    t = th.linspace(-zeros + 0.5, zeros - 0.5, 2 * zeros) * math.pi
    return (sinc(t) * winodd).view(1, 1, -1)


def downsample2(x: th.Tensor, zeros: int = 56) -> th.Tensor:
    if x.shape[-1] % 2 != 0:
        x = F.pad(x, (0, 1))
    xeven = x[..., ::2]
    xodd = x[..., 1::2]
    *other, time_len = xodd.shape
    kernel = kernel_downsample2(zeros).to(x)
    out = xeven + F.conv1d(xodd.view(-1, 1, time_len), kernel, padding=zeros)[..., :-1].view(*other, time_len)
    return out.view(*other, -1).mul(0.5)


class BLSTM(nn.Module):
    def __init__(self, dim: int, layers: int = 2, bi: bool = True):
        super().__init__()
        self.lstm = nn.LSTM(bidirectional=bi, num_layers=layers, hidden_size=dim, input_size=dim)
        self.linear = nn.Linear(2 * dim, dim) if bi else None

    def forward(self, x: th.Tensor, hidden=None):
        x, hidden = self.lstm(x, hidden)
        if self.linear is not None:
            x = self.linear(x)
        return x, hidden


class DemucsDNS64(nn.Module):
    def __init__(
        self,
        chin: int = 1,
        chout: int = 1,
        hidden: int = 64,
        depth: int = 5,
        kernel_size: int = 8,
        stride: int = 4,
        causal: bool = True,
        resample: int = 4,
        growth: float = 2.0,
        max_hidden: int = 10_000,
        normalize: bool = True,
        glu: bool = True,
        floor: float = 1e-3,
        sample_rate: int = 16_000,
    ):
        super().__init__()
        self.chin = chin
        self.chout = chout
        self.hidden = hidden
        self.depth = depth
        self.kernel_size = kernel_size
        self.stride = stride
        self.causal = causal
        self.floor = floor
        self.resample = resample
        self.normalize = normalize
        self.sample_rate = sample_rate

        self.encoder = nn.ModuleList()
        self.decoder = nn.ModuleList()
        activation = nn.GLU(1) if glu else nn.ReLU()
        ch_scale = 2 if glu else 1

        for index in range(depth):
            encode = [
                nn.Conv1d(chin, hidden, kernel_size, stride),
                nn.ReLU(),
                nn.Conv1d(hidden, hidden * ch_scale, 1),
                activation,
            ]
            self.encoder.append(nn.Sequential(*encode))

            decode = [
                nn.Conv1d(hidden, ch_scale * hidden, 1),
                activation,
                nn.ConvTranspose1d(hidden, chout, kernel_size, stride),
            ]
            if index > 0:
                decode.append(nn.ReLU())
            self.decoder.insert(0, nn.Sequential(*decode))
            chout = hidden
            chin = hidden
            hidden = min(int(growth * hidden), max_hidden)

        self.lstm = BLSTM(chin, bi=not causal)

    def valid_length(self, length: int) -> int:
        length = math.ceil(length * self.resample)
        for _ in range(self.depth):
            length = math.ceil((length - self.kernel_size) / self.stride) + 1
            length = max(length, 1)
        for _ in range(self.depth):
            length = (length - 1) * self.stride + self.kernel_size
        return int(math.ceil(length / self.resample))

    def forward(self, mix: th.Tensor) -> th.Tensor:
        if mix.dim() == 2:
            mix = mix.unsqueeze(1)
        if self.normalize:
            mono = mix.mean(dim=1, keepdim=True)
            std = mono.std(dim=-1, keepdim=True)
            mix = mix / (self.floor + std)
        else:
            std = 1.0
        length = mix.shape[-1]
        x = F.pad(mix, (0, self.valid_length(length) - length))
        if self.resample == 2:
            x = upsample2(x)
        elif self.resample == 4:
            x = upsample2(upsample2(x))
        skips = []
        for encode in self.encoder:
            x = encode(x)
            skips.append(x)
        x = x.permute(2, 0, 1)
        x, _ = self.lstm(x)
        x = x.permute(1, 2, 0)
        for decode in self.decoder:
            skip = skips.pop(-1)
            x = x + skip[..., : x.shape[-1]]
            x = decode(x)
        if self.resample == 2:
            x = downsample2(x)
        elif self.resample == 4:
            x = downsample2(downsample2(x))
        x = x[..., :length]
        return std * x


def load_demucs_dns64_offline(state_dict_path: str, device: str = "cpu") -> DemucsDNS64:
    model = DemucsDNS64(hidden=64, sample_rate=16_000)
    state_dict = th.load(state_dict_path, map_location=device, weights_only=True)
    model.load_state_dict(state_dict, strict=True)
    model.to(device)
    model.eval()
    return model
