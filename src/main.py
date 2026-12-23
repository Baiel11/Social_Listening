import argparse
import logging

from .pipeline import COLLECTORS, run

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    parser = argparse.ArgumentParser(description="O! social listening collector")
    parser.add_argument("--platform", choices=COLLECTORS, default="youtube")
    run(parser.parse_args().platform)
