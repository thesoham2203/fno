import inspect
from chronos import Chronos2Pipeline

print("=== Chronos2Pipeline.predict docstring / source ===")
print(inspect.getsource(Chronos2Pipeline._prepare_inputs_for_Inference) if hasattr(Chronos2Pipeline, "_prepare_inputs_for_Inference") else "")
print(inspect.getsource(Chronos2Pipeline.predict)[:4000])
print("\n=== Chronos2Pipeline.predict_quantiles ===")
print(inspect.getsource(Chronos2Pipeline.predict_quantiles)[:3000])
