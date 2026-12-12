"""Launch the platformer when this file is run."""

from argparse import ArgumentParser

from game import run


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--sandbox", action="store_true", help="Show live tuning controls beside the level.")
    args = parser.parse_args()
    run(sandbox_enabled=args.sandbox)
