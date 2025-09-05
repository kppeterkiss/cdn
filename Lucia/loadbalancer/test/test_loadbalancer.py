from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock
from app.loadbalancer import app

client = TestClient(app)

@patch("httpx.AsyncClient.get")
def test_forward_endpoint_success(mock_get):
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {"id": "123", "data": "test content"}

    mock_get.return_value = mock_response
    response = client.get("/forward/123")

    assert response.status_code == 200
    assert response.json() == {'data': 'test content', 'id': '123'}
    
    mock_get.assert_called_once()
    call_args = mock_get.call_args[0][0]
    assert "http://deliverer:8000/content/123" in call_args


