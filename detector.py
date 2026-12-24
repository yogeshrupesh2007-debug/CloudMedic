"""Learn the joint distribution of CPU and memory on this laptop."""
class Detector:
    def __init__(self, target=60):
        self.target = target
        self.rows = []
        self.model = None
        self.live = None
        self.demo = None

    def observe(self, sample):
        if self.model is None:
            self.rows.append(sample)
            if len(self.rows) == self.target:
                from sklearn.ensemble import IsolationForest
                self.model = IsolationForest(n_estimators=100, contamination=0.05,
                                             random_state=42).fit(self.rows)
                return "Baseline ready • live scoring begins next sample"
        else:
            self.live = self.score(sample)

    def score(self, sample):
        margin = float(self.model.decision_function([sample])[0])
        return dict(label="Unusual" if margin < 0 else "Typical", margin=margin)

    def simulate(self):
        if self.model is not None:
            self.demo = self.score([99.0, 98.0])
            return "Synthetic test • " + self.demo["label"]

    def state(self):
        return dict(count=len(self.rows), target=self.target, ready=self.model is not None,
                    live=self.live, demo=self.demo)
