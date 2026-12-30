"""Execute selected portfolio notebooks and retain their rendered outputs."""
import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]

# External market data may be unavailable on hosted runners. Never count a
# missing capture as a successful execution.
LIVE_SNAPSHOTS = {
    "03-financial-risk/05-enterprise-risk-advisory/07-valuation-counterparty/pricing-uncertainty-bounds/aplicacion-spy-bid-ask.ipynb": "04-quant-strategy-and-products/derivatives-and-pricing/02-superficie-de-volatilidad-sin-arbitraje/observed_options/output",
}


def missing_live_snapshot(relative):
    snapshot = LIVE_SNAPSHOTS.get(relative.as_posix())
    return bool(snapshot and not all((ROOT / snapshot / name).is_file()
                                     for name in ("manifest.json", "spy_quotes.csv")))


def notebooks(arguments):
    if arguments.all:
        return sorted(ROOT.rglob("*.ipynb"))
    return [ROOT / value for value in arguments.notebooks]


def main():
    import nbformat
    from nbclient import NotebookClient
    from nbclient.exceptions import CellExecutionError, CellTimeoutError, DeadKernelError

    parser = argparse.ArgumentParser()
    parser.add_argument("--all", action="store_true", help="execute every Jupyter notebook")
    parser.add_argument("--require-live", action="store_true",
                        help="fail if a full run cannot execute a live-data notebook")
    parser.add_argument("--output", default="artifacts/notebooks")
    parser.add_argument("notebooks", nargs="*", help="repository-relative notebook paths")
    args = parser.parse_args()
    selected = notebooks(args)
    if not selected:
        print("No notebooks selected.")
        return
    destination = ROOT / args.output
    destination.mkdir(parents=True, exist_ok=True)
    results = []
    for source in selected:
        if not source.is_file() or source.suffix != ".ipynb":
            raise ValueError(f"invalid notebook path: {source.relative_to(ROOT)}")
        relative = source.relative_to(ROOT)
        if args.all and not args.require_live and missing_live_snapshot(relative):
            results.append({"notebook": str(relative), "status": "skipped_live",
                            "reason": "Cboe capture unavailable; run explicitly or use --require-live"})
            print(f"SKIPPED LIVE {relative}: no local capture", flush=True)
            continue
        target = destination / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        notebook = nbformat.read(source, as_version=4)
        result = {"notebook": str(relative), "status": "passed"}
        try:
            NotebookClient(notebook, timeout=1800, kernel_name="python3",
                           resources={"metadata": {"path": str(source.parent)}}).execute()
        except (CellExecutionError, CellTimeoutError, DeadKernelError) as error:
            # Keep going so one failure does not hide the state of the remaining notebooks.
            result.update(status="failed", error=str(error))
            print(f"FAILED {relative}\n{error}", file=sys.stderr, flush=True)
        nbformat.write(notebook, target)
        result["artifact"] = str(target.relative_to(ROOT)) if target.is_relative_to(ROOT) else str(target)
        results.append(result)
    (destination / "results.json").write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(results, indent=2))
    failed = [item["notebook"] for item in results if item["status"] == "failed"]
    if failed:
        raise SystemExit(f"{len(failed)} of {len(results)} notebooks failed:\n" + "\n".join(failed))


if __name__ == "__main__":
    main()
