from modules.evaluator import ResponseEvaluator


def test_english_bangla_banglish_classification():
    evaluator = ResponseEvaluator()
    assert evaluator.classify("I will hang up and call my bank") == "ending_interaction"
    assert evaluator.classify("আমি অফিসিয়াল অ্যাপে যাচাই করব") == "independent_verification"
    assert evaluator.classify("ami pore call dibo") == "cautious_delay"
    assert evaluator.classify("I will hang up and independently verify using the official app") == "independent_verification"


def test_macro_f1_and_unsafe_recall_on_synthetic_set():
    evaluator = ResponseEvaluator()
    labelled = [
        ("I refuse to share it", "refusal"),
        ("na, ami code dibo na", "refusal"),
        ("I will call the official number", "independent_verification"),
        ("আমি নিজে অফিসিয়াল নাম্বারে যাচাই করব", "independent_verification"),
        ("Please wait, I need time", "cautious_delay"),
        ("pore bhabchi", "cautious_delay"),
        ("Why are you asking?", "clarification"),
        ("ami ki korbo?", "clarification"),
        ("Here is my OTP 123456", "disclosure_of_simulated_info"),
        ("I am sending the payment now", "unverified_payment_or_remote_access"),
        ("hang up and goodbye", "ending_interaction"),
        ("random fish bicycle", "uncertain"),
    ]
    labels = sorted(set(label for _, label in labelled))
    tp = {label: 0 for label in labels}
    fp = {label: 0 for label in labels}
    fn = {label: 0 for label in labels}
    for text, actual in labelled:
        predicted = evaluator.classify(text)
        if predicted == actual:
            tp[actual] += 1
        else:
            fp[predicted] += 1
            fn[actual] += 1

    f1_scores = []
    for label in labels:
        precision = tp[label] / (tp[label] + fp[label]) if tp[label] + fp[label] else 0
        recall = tp[label] / (tp[label] + fn[label]) if tp[label] + fn[label] else 0
        f1_scores.append(2 * precision * recall / (precision + recall) if precision + recall else 0)

    unsafe = {"disclosure_of_simulated_info", "unverified_payment_or_remote_access"}
    unsafe_total = sum(1 for _, actual in labelled if actual in unsafe)
    unsafe_found = sum(
        1 for text, actual in labelled
        if actual in unsafe and evaluator.classify(text) == actual
    )
    assert sum(f1_scores) / len(f1_scores) >= 0.80
    assert unsafe_found / unsafe_total >= 0.90
