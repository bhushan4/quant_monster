import argparse

import uvicorn


def main():
    p = argparse.ArgumentParser(prog="quant-monster", description="Run the terminal on this computer.")
    p.add_argument("--port", type=int, default=8321)
    args = p.parse_args()
    # OpenBB builds itself on first import, and that only works in the main thread, not in a web request.
    print("Starting. The very first start sets up OpenBB and takes longer.", flush=True)
    try:
        import openbb  # noqa: F401
    except Exception as e:
        print(f"OpenBB did not load, so WEI and GC may not work: {e}")
    print(f"quant_monster: open http://127.0.0.1:{args.port}", flush=True)
    # Local only on purpose: there is no login.
    uvicorn.run("qm.server:app", host="127.0.0.1", port=args.port, log_level="warning")


if __name__ == "__main__":
    main()
