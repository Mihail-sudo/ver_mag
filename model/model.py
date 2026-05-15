from xgboost import XGBClassifier

model = XGBClassifier()
model.load_model("model/xgboost.json")
