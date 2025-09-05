from fastapi.testclient import TestClient
from unittest.mock import patch, mock_open
from app.origin import app, generate_files

client = TestClient(app)

# Test the file endpoint with a successful file read
@patch("builtins.open", new_callable=mock_open, read_data='{"test": "data"}')
def test_file_endpoint_success(x):
    response = client.get("/file/test_file.json")
    assert response.status_code == 200
    assert response.json() == {"File id": "test_file.json", "content": '{"test": "data"}'}
    


# Test the generate_files function for popular content
@patch("builtins.open", new_callable=mock_open)
@patch("json.dump")
def test_generate_files_popular(mock_json_dump, mock_file):
    generate_files(2, True, "thesis/src/origin/test/resources/")

    assert mock_file.call_count == 2
    assert mock_json_dump.call_count == 2

    first_call_args = mock_file.call_args_list[0][0]
    assert "generated_0_popular.json" in first_call_args[0]
    assert first_call_args[1] == "w"

# Test the generate_files function for non-popular content
@patch("builtins.open", new_callable=mock_open)
@patch("json.dump")
def test_generate_files_non_popular(mock_json_dump, mock_file):
    generate_files(2, False, "thesis/src/origin/test/resources/")
    
    assert mock_file.call_count == 2
    assert mock_json_dump.call_count == 2
    first_call_args = mock_file.call_args_list[0][0]
    assert "generated_0_non_popular.json" in first_call_args[0]
    assert first_call_args[1] == "w"
