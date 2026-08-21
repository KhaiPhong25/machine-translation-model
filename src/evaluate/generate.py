"""Deterministic batched translation generation"""

import unicodedata


def generate_translations(
    *, model, tokenizer, dataset, batch_size: int, max_source_length: int,
    max_new_tokens: int, num_beams: int
) -> tuple[list[str], list[str]]:
    import torch

    predictions: list[str] = []
    references: list[str] = []
    with torch.inference_mode():
        for start in range(0, len(dataset), batch_size):
            stop = min(start + batch_size, len(dataset))
            batch = dataset[start:stop]
            encoded = tokenizer(
                batch["input"],
                return_tensors="pt",
                padding=True,
                truncation=True,
                max_length=max_source_length,
                pad_to_multiple_of=8,
            ).to("cuda")
            output_ids = model.generate(
                **encoded,
                max_new_tokens=max_new_tokens,
                num_beams=num_beams,
                do_sample=False,
                early_stopping=True,
            )
            decoded = tokenizer.batch_decode(output_ids, skip_special_tokens=True)
            predictions.extend(
                unicodedata.normalize("NFC", text.strip()) for text in decoded
            )
            references.extend(
                unicodedata.normalize("NFC", text.strip())
                for text in batch["target"]
            )
            if start == 0 or stop == len(dataset) or stop % 1_000 == 0:
                print(f"Generated {stop:,}/{len(dataset):,} translations")
    return predictions, references
