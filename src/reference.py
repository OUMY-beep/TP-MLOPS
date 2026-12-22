import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score
train = pd.read_csv('data/prepare/train.csv')
test = pd.read_csv('data/prepare/test.csv')
Xtr, ytr = train.drop(columns='fraude'), train['fraude']
Xte, yte = test.drop(columns='fraude'), test['fraude']
m = LogisticRegression(max_iter=1000).fit(Xtr, ytr)     # modele de reference
print('reference F1 =', round(f1_score(yte, m.predict(Xte)), 4))
