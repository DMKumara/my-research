def update_runner():
    with open('scripts/run_all_benchmarks.py', 'r', encoding='utf-8') as f:
        text = f.read()

    target = '"status": "CERTIFIED_AND_REPRODUCIBLE"'
    replacement = '''"status": "AGGREGATION_ONLY" if args.skip_run else "REEXECUTED_AND_VERIFIED",
        "reexecution_status": "NOT_REEXECUTED" if args.skip_run else "FRESH_EXECUTION_COMPLETED",
        "manifest_certification_note": (
            "Aggregated precomputed benchmark JSON artifacts. Audio metrics were not recalculated in this invocation."
            if args.skip_run else
            "All benchmark suites re-executed fresh with verified assertions and complete dependency environment."
        )'''
    assert target in text, "Target string not found!"
    text = text.replace(target, replacement)
    with open('scripts/run_all_benchmarks.py', 'w', encoding='utf-8') as f:
        f.write(text)
    print("Updated scripts/run_all_benchmarks.py successfully.")

if __name__ == '__main__':
    update_runner()
