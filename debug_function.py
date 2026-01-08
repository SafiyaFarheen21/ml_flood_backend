from src.serve.app import predict_grid, GridFeatures
import asyncio
from typing import Optional

async def debug_call():
    # Mock payload
    payload = GridFeatures(points=[[12.97, 77.59], [26.14, 91.73]])
    try:
        # Note: predict_grid is NOT async in app.py snippet I saw, but it might be.
        # Snippet 171: def predict_grid(...)
        # It's sync.
        from src.serve.app import predict_grid
        result = predict_grid(payload, x_api_key="dev-test-key")
        print("Call success")
        import json
        json.dumps(result)
        print("Serialization success")
    except Exception as e:
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(debug_call())
