# Evaluating the face recognition prototype

## Historical conference paper results

| Reported metric | Value | Source |
|---|---:|---|
| Python recognition accuracy | 96.8% | Section V, conclusion, page 6 |
| TensorFlow.js recognition accuracy | 94.3% | Section V, conclusion, page 6 |
| Final training accuracy | 96.8% | Table II, page 4 |
| Final validation accuracy | 95.1% | Table II, page 4 |
| Authentication classification accuracy stated in text | 94% | Table III, page 5 |
| Dual deployment classification accuracy stated in text | 95% | Table IV, page 5 |

These are figures reported in the supplied conference PDF, not verified performance of this code. Some confusion-matrix totals differ from the stated accuracy. A new test is necessary to substantiate any resume or repository performance claim for the new implementation.

## New evaluation protocol

Collect images only from informed, consenting participants. Use disjoint enrollment and verification pictures, varied lighting and pose, and both genuine and impostor pairs. Do not commit participants' images, biometric encodings, or subject identities.

For the Python implementation, create a private CSV with columns `enrollment,probe,expected_match`. Relative paths resolve from the CSV directory. Use 1 for a genuine pair and 0 for an impostor pair.

```csv
enrollment,probe,expected_match
subject_a_enroll.jpg,subject_a_test.jpg,1
subject_a_enroll.jpg,subject_b_test.jpg,0
```

```bash
python evaluate.py /path/to/private/pairs.csv
```

The script counts an unusable capture as a rejected verification attempt, reports failed captures separately and calculates TP, TN, FP, FN, accuracy, precision, recall, F1, false acceptance and false rejection rates. Test sample counts and conditions must accompany every result. Keep enrollment data private. Repeat equivalent tests in the browser, with separately enrolled browser descriptors, rather than assuming Python results apply to browser mode.
