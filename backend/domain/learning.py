import numpy as np
from sklearn.covariance import MinCovDet

def features(row):
    return [row['expected_l']-row['actual_l'],row['cloud_ntu']]

def calculate(data):
    rows=data['reference']
    base,verify=rows[:-9],rows[-9:]
    fit=MinCovDet(random_state=24,support_fraction=.8).fit([features(x) for x in base])
    cutoff=float(np.quantile(fit.mahalanobis([features(x) for x in verify]),.95))
    score=float(fit.mahalanobis([features(data['candidate'])])[0])
    return {'distance':round(score,5),'cutoff':round(cutoff,5),'holdout':len(verify),'train':len(base)}
