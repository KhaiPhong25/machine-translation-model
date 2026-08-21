"""Build/load the tokenized train and validation dataset"""


def build_tokenized_data(
    tokenizer, max_source_length: int, max_target_length: int,
    data_root: str = "/data", num_proc: int = 16
):
    from datasets import load_dataset

    dataset = load_dataset(
        "json",
        data_files={
            "train": f"{data_root}/train.jsonl",
            "validation": f"{data_root}/valid.jsonl",
        },
    )

    def preprocess(batch: dict) -> dict:
        inputs = tokenizer(
            batch["input"], max_length=max_source_length, truncation=True
        )
        labels = tokenizer(
            text_target=batch["target"],
            max_length=max_target_length,
            truncation=True,
        )
        inputs["labels"] = labels["input_ids"]
        return inputs

    return dataset.map(
        preprocess,
        batched=True,
        batch_size=1_000,
        num_proc=num_proc,
        remove_columns=dataset["train"].column_names,
        desc="Tokenizing MedEV",
    )


def load_tokenized_data(path):
    from datasets import load_from_disk

    return load_from_disk(str(path))
