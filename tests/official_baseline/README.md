# The official numbers

The official verifier scripts' output on the organizers' sample submission, run unchanged
on Kaggle's own `kickmix.so` on Dec 1 2026:

    scripts/verify_official.sh kaggle invsqrt  data/sample_submission/invsqrt.kmb
    scripts/verify_official.sh kaggle dqi      data/sample_submission/dqi.kmb
    scripts/verify_official.sh kaggle dfthcsos data/sample_submission/dfthcsos

`tests/kit_test.py` holds our verifier and cost model to these, digit for digit.
