import joblib, pandas as pd
m = joblib.load('models/model.pkl')
df = pd.read_csv('data/transactions.csv')
X = df.drop(columns='fraude')
train = pd.read_csv('data/prepare/train.csv')
test = pd.read_csv('data/prepare/test.csv')
Xtr, ytr = train.drop(columns='fraude'), train['fraude']
Xte, yte = test.drop(columns='fraude'), test['fraude']
CAS = pd.DataFrame([{'montant': 1800.0, 'anciennete': 30, 'freq_24h': 4, 'nuit': 1}])
