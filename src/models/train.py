import argparse
import logging
import os

from src.models.baseline import train_xgboost_baseline, train_xgboost_with_dataset


def setup_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Model training entrypoint")
    parser.add_argument(
        "--model",
        type=str,
        default="xgboost",
        choices=["xgboost", "convlstm"],
        help="Which model to train.",
    )
    parser.add_argument(
        "--dataset",
        type=str,
        default="data/processed/dataset.csv",
        help="Path to training dataset CSV file. Model trains ONCE on this, then predicts on new user data.",
    )
    args = parser.parse_args()

    setup_logging()

    if args.model == "xgboost":
        if not os.path.exists(args.dataset):
            logging.error(
                "Dataset file not found: %s. Please generate it first or specify a different path.",
                args.dataset,
            )
            raise FileNotFoundError(
                f"Dataset file not found: {args.dataset}. "
                "Use generate_huge_dataset.py to create it, or specify --dataset path."
            )

        logging.info("Training XGBoost model with dataset: %s", args.dataset)
        train_xgboost_with_dataset(args.dataset)
    else:
        from src.models.convlstm import train_convlstm_stub

        logging.info("Training ConvLSTM (stub)...")
        train_convlstm_stub()


if __name__ == "__main__":
    main()


