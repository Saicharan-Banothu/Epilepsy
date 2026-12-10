"""Knowledge-Based Cognitive Prototype - the patent's system architecture (Fig. 1), one module
per layer:

    acquisition.py     DATA ACQUISITION LAYER    survey-based assessment + game-based interaction
    preprocessing.py   DATA PREPROCESSING LAYER  cleaning, normalisation, encoding, noise removal
    mining.py          ANALYTICS & MINING LAYER  EDA, Association Rule Mining (Apriori)
    knowledge.py       COGNITIVE KNOWLEDGE BASE  expert rules + rules learned from the child's data
    decision.py        COGNITIVE INTELLIGENCE &  profiling, attention-pattern analysis,
                       DECISION ENGINE           emotion & anxiety mapping, rule-based reasoning
    learner.py         (machine-learning models used by the decision/recommendation layers)
    recommendation.py  RECOMMENDATION ENGINE     personalised strategies, adaptive difficulty,
                                                 focus & memory exercise selection
    feedback.py        FEEDBACK & VISUALIZATION  progress, trends, EDA figures, reports
    engine.py          orchestrates the layers (the "Analytical Engine")

Everything is pure Python so it runs on desktop, in the browser and on Android.
"""
