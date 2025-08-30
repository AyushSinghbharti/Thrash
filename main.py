from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Dict, Any, List, Optional
import json
import uuid
from datetime import datetime

# Load initial API definitions
with open("APISdef.json", "r") as f:
    dataBase = json.load(f)

app = FastAPI()

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000", "http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Store for dynamic routes
dynamic_routes = {}
created_apis = []

# Pydantic models for API definition
class FieldSchema(BaseModel):
    name: str
    type: str
    required: bool
    location: Optional[str] = "body"  # for request fields

class APIDefinition(BaseModel):
    name: str
    endpoint: str
    method: str
    description: str
    responseSchema: List[FieldSchema]
    requestSchema: List[FieldSchema]

@app.get("/")
def read_root():
    return dataBase

@app.get("/api/data")
def get_api_data():
    return {"message": "API data loaded successfully", "apis": dataBase}

@app.get("/name")
def get_name(name: str):
    return {"message": f"Hello {name}! API is working correctly."}

@app.post("/api/create")
async def create_dynamic_api(api_def: APIDefinition):
    """Create a new dynamic API endpoint"""
    try:
        # Validate endpoint format
        if not api_def.endpoint.startswith('/'):
            api_def.endpoint = '/' + api_def.endpoint
        
        # Check if endpoint already exists
        route_key = f"{api_def.method}:{api_def.endpoint}"
        if route_key in dynamic_routes:
            raise HTTPException(status_code=400, detail=f"API endpoint {api_def.method} {api_def.endpoint} already exists")
        
        # Generate unique ID for this API
        api_id = str(uuid.uuid4())
        
        # Create API record
        api_record = {
            "id": api_id,
            "name": api_def.name,
            "endpoint": api_def.endpoint,
            "method": api_def.method,
            "description": api_def.description,
            "responseSchema": [field.dict() for field in api_def.responseSchema],
            "requestSchema": [field.dict() for field in api_def.requestSchema],
            "created_at": datetime.now().isoformat(),
            "status": "active"
        }
        
        # Store the API definition
        dynamic_routes[route_key] = api_record
        created_apis.append(api_record)
        
        # Generate sample response based on schema
        sample_response = {}
        for field in api_def.responseSchema:
            if field.name:
                if field.type == "string":
                    sample_response[field.name] = "sample_string"
                elif field.type == "number":
                    sample_response[field.name] = 123
                elif field.type == "boolean":
                    sample_response[field.name] = True
                elif field.type == "array":
                    sample_response[field.name] = ["item1", "item2"]
                elif field.type == "object":
                    sample_response[field.name] = {"key": "value"}
                elif field.type == "date":
                    sample_response[field.name] = "2024-01-01T00:00:00Z"
        
        # Add the endpoint dynamically to FastAPI
        endpoint_path = api_def.endpoint
        
        def create_endpoint_handler(api_record, sample_response):
            async def dynamic_endpoint(request: Request):
                return {
                    "message": f"Dynamic API '{api_record['name']}' called successfully",
                    "endpoint": api_record['endpoint'],
                    "method": api_record['method'],
                    "data": sample_response,
                    "timestamp": datetime.now().isoformat()
                }
            return dynamic_endpoint
        
        # Add route to FastAPI app
        handler = create_endpoint_handler(api_record, sample_response)
        
        if api_def.method.upper() == "GET":
            app.add_api_route(endpoint_path, handler, methods=["GET"])
        elif api_def.method.upper() == "POST":
            app.add_api_route(endpoint_path, handler, methods=["POST"])
        elif api_def.method.upper() == "PUT":
            app.add_api_route(endpoint_path, handler, methods=["PUT"])
        elif api_def.method.upper() == "DELETE":
            app.add_api_route(endpoint_path, handler, methods=["DELETE"])
        elif api_def.method.upper() == "PATCH":
            app.add_api_route(endpoint_path, handler, methods=["PATCH"])
        
        return {
            "success": True,
            "message": f"API '{api_def.name}' created successfully",
            "api_id": api_id,
            "endpoint": api_def.endpoint,
            "method": api_def.method,
            "sample_response": sample_response
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to create API: {str(e)}")

@app.get("/api/list")
def list_created_apis():
    """List all created dynamic APIs"""
    return {
        "success": True,
        "count": len(created_apis),
        "apis": created_apis
    }

@app.delete("/api/delete/{api_id}")
def delete_api(api_id: str):
    """Delete a dynamic API by ID"""
    try:
        # Find the API to delete
        api_to_delete = None
        for api in created_apis:
            if api["id"] == api_id:
                api_to_delete = api
                break
        
        if not api_to_delete:
            raise HTTPException(status_code=404, detail="API not found")
        
        # Remove from storage
        route_key = f"{api_to_delete['method']}:{api_to_delete['endpoint']}"
        if route_key in dynamic_routes:
            del dynamic_routes[route_key]
        
        created_apis[:] = [api for api in created_apis if api["id"] != api_id]
        
        return {
            "success": True,
            "message": f"API '{api_to_delete['name']}' deleted successfully"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to delete API: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)