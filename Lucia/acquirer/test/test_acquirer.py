from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock
from app.acquirer import app

client = TestClient(app)

@patch("httpx.AsyncClient.get")
def test_acquire_endpoint_success(mock_get):
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {"id": "123", "data": "test content"}

    mock_get.return_value = mock_response
    response = client.get("/acquire/123")

    assert response.status_code == 200
    assert response.json() == "{\'id\': \'123\', \'data\': \'test content\'}"
    
    mock_get.assert_called_once()
    call_args = mock_get.call_args[0][0]
    assert "http://fetcher:8000/fetch/123" in call_args


