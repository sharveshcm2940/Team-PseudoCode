from ml_models.bkt import BayesianKnowledgeTracer


engine = BayesianKnowledgeTracer()
concept = "html_forms"
attempts = [True, True, False, True, True, True, True]

print("\n========== BKT STUDENT MASTERY DEMO (WEB & MOBILE) ==========")
print(f"Concept: {concept}")
print(f"Initial Mastery: {engine.get_mastery(concept) * 100:.2f}%")

for number, answer in enumerate(attempts, start=1):
    result = engine.update_concept(concept, answer)
    status = "Correct" if answer else "Incorrect"
    print(
        f"Attempt {number} | "
        f"Answer: {status:<9} | "
        f"BKT Mastery: {result.mastery_percentage:6.2f}% | "
        f"Raw Accuracy: {result.raw_accuracy * 100:6.2f}% | "
        f"Mastered: {result.is_mastered}"
    )

print("=============================================================")
