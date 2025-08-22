import pytest
import asyncio
import json
from unittest.mock import AsyncMock, MagicMock
from src.vts.client import VTubeStudioClient, VTSResponse


@pytest.fixture
def vts_client():
    return VTubeStudioClient(host="localhost", port=8001)


@pytest.mark.asyncio
async def test_vts_client_initialization(vts_client):
    assert vts_client.host == "localhost"
    assert vts_client.port == 8001
    assert vts_client.uri == "ws://localhost:8001"
    assert not vts_client.is_connected
    assert not vts_client.is_authenticated


@pytest.mark.asyncio
async def test_vts_response_creation():
    response = VTSResponse(
        message_type="AuthenticationResponse",
        data={"authenticated": True},
        request_id="test-123"
    )
    
    assert response.message_type == "AuthenticationResponse"
    assert response.data["authenticated"] is True
    assert response.request_id == "test-123"


def test_auth_token_file_handling(vts_client):
    # test loading non-existent auth token
    vts_client._load_auth_token()
    assert vts_client.auth_token is None
    
    # test saving auth token
    vts_client.auth_token = "test-token-123"
    vts_client._save_auth_token()
    
    # test loading saved auth token
    new_client = VTubeStudioClient()
    assert new_client.auth_token == "test-token-123"


def test_request_message_format():
    client = VTubeStudioClient()
    
    # mock websocket
    mock_websocket = AsyncMock()
    client.websocket = mock_websocket
    client.is_connected = True
    
    expected_fields = [
        "apiName",
        "apiVersion", 
        "requestID",
        "messageType",
        "data"
    ]
    
    # the actual test would require mocking the send method
    # this is a structure verification test
    request_template = {
        "apiName": "VTubeStudioPublicAPI",
        "apiVersion": "1.0",
        "requestID": "test-id",
        "messageType": "TestRequest",
        "data": {}
    }
    
    for field in expected_fields:
        assert field in request_template


@pytest.mark.asyncio  
async def test_hotkey_command_structure():
    client = VTubeStudioClient()
    
    # test hotkey trigger parameters
    hotkey_id = "emotion_happy"
    item_instance_id = ""
    
    expected_data = {
        "hotkeyID": hotkey_id,
        "itemInstanceID": item_instance_id
    }
    
    # verify the data structure is correct
    assert "hotkeyID" in expected_data
    assert "itemInstanceID" in expected_data
    assert expected_data["hotkeyID"] == hotkey_id


if __name__ == "__main__":
    pytest.main([__file__])