"""SacreBLEU metrics matching the MADLAD-400 reporting protocol"""


def score_translations(predictions: list[str], references: list[str]) -> dict:
    from sacrebleu.metrics import BLEU, CHRF

    bleu = BLEU(
        lowercase=False,
        tokenize="13a",
        smooth_method="exp",
        effective_order=False,
    )
    chrf = CHRF(
        char_order=6,
        word_order=0,
        beta=2,
        lowercase=False,
        whitespace=False,
        eps_smoothing=False,
    )
    bleu_score = bleu.corpus_score(predictions, [references])
    chrf_score = chrf.corpus_score(predictions, [references])
    return {
        "bleu": bleu_score.score,
        "chrf": chrf_score.score,
        "bleu_signature": str(bleu.get_signature()),
        "chrf_signature": str(chrf.get_signature()),
    }
