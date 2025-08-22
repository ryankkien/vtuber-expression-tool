#!/usr/bin/env python3

import asyncio
import json
from pathlib import Path
import sys

# add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.vts.client import VTubeStudioClient


async def test_connection(host="localhost", port=8001):
    print(f"=== vtubestudio connection test ({host}:{port}) ===")
    
    client = VTubeStudioClient(host=host, port=port)
    
    try:
        print("connecting...")
        if await client.connect():
            print("✓ connected to vtubestudio")
            
            print("authenticating...")
            if await client.authenticate():
                print("✓ authenticated successfully")
                return client
            else:
                print("✗ authentication failed")
                print("make sure to approve the plugin in vtubestudio")
        else:
            print("✗ connection failed")
            print("make sure vtubestudio is running and api is enabled")
    
    except Exception as e:
        print(f"✗ error: {e}")
    
    return None


async def test_model_info(client):
    print("\n=== model information ===")
    
    try:
        model_info = await client.get_current_model()
        if model_info:
            print(f"model name: {model_info.get('modelName', 'unknown')}")
            print(f"model id: {model_info.get('modelID', 'unknown')}")
            print(f"model loaded: {model_info.get('modelLoaded', False)}")
        else:
            print("no model information available")
    
    except Exception as e:
        print(f"error getting model info: {e}")


async def test_hotkeys(client):
    print("\n=== available hotkeys ===")
    
    try:
        hotkeys = await client.get_hotkeys()
        if hotkeys:
            print(f"found {len(hotkeys)} hotkeys:")
            for hotkey in hotkeys[:10]:  # show first 10
                print(f"  {hotkey.get('hotkeyID', 'unknown')}: {hotkey.get('name', 'no name')}")
            
            if len(hotkeys) > 10:
                print(f"  ... and {len(hotkeys) - 10} more")
        else:
            print("no hotkeys available")
    
    except Exception as e:
        print(f"error getting hotkeys: {e}")


async def test_hotkey_trigger(client, hotkey_id=""):
    print(f"\n=== hotkey trigger test ===")
    
    if not hotkey_id:
        # get first available hotkey
        try:
            hotkeys = await client.get_hotkeys()
            if hotkeys:
                hotkey_id = hotkeys[0].get('hotkeyID', '')
            
            if not hotkey_id:
                print("no hotkeys available to test")
                return
        except:
            print("cannot get hotkeys for testing")
            return
    
    print(f"triggering hotkey: {hotkey_id}")
    
    try:
        success = await client.trigger_hotkey(hotkey_id)
        if success:
            print("✓ hotkey triggered successfully")
        else:
            print("✗ hotkey trigger failed")
    
    except Exception as e:
        print(f"error triggering hotkey: {e}")


async def test_parameter_control(client):
    print("\n=== parameter control test ===")
    
    # test setting a common parameter
    parameter_id = "FaceAngleY"
    test_value = 5.0
    
    print(f"setting parameter {parameter_id} to {test_value}")
    
    try:
        success = await client.set_parameter_value(parameter_id, test_value)
        if success:
            print("✓ parameter set successfully")
            
            # reset to neutral
            await asyncio.sleep(2)
            await client.set_parameter_value(parameter_id, 0.0)
            print("✓ parameter reset to neutral")
        else:
            print("✗ parameter set failed")
    
    except Exception as e:
        print(f"error setting parameter: {e}")


async def test_statistics(client):
    print("\n=== vtubestudio statistics ===")
    
    try:
        stats = await client.get_statistics()
        if stats:
            print(f"vts version: {stats.get('vTubeStudioVersion', 'unknown')}")
            print(f"current model: {stats.get('currentModelName', 'none')}")
            print(f"fps: {stats.get('fps', 'unknown')}")
        else:
            print("no statistics available")
    
    except Exception as e:
        print(f"error getting statistics: {e}")


async def interactive_mode(client):
    print("\n=== interactive mode ===")
    print("commands:")
    print("  h <hotkey_id> - trigger hotkey")
    print("  p <param_id> <value> - set parameter")
    print("  info - show model info")
    print("  hotkeys - list hotkeys")
    print("  stats - show statistics")
    print("  quit - exit")
    
    while True:
        try:
            cmd = input("\nvts> ").strip().split()
            if not cmd:
                continue
            
            if cmd[0] == "quit":
                break
            
            elif cmd[0] == "h" and len(cmd) > 1:
                await client.trigger_hotkey(cmd[1])
                print(f"triggered: {cmd[1]}")
            
            elif cmd[0] == "p" and len(cmd) > 2:
                param_id = cmd[1]
                value = float(cmd[2])
                await client.set_parameter_value(param_id, value)
                print(f"set {param_id} = {value}")
            
            elif cmd[0] == "info":
                await test_model_info(client)
            
            elif cmd[0] == "hotkeys":
                await test_hotkeys(client)
            
            elif cmd[0] == "stats":
                await test_statistics(client)
            
            else:
                print("unknown command")
        
        except KeyboardInterrupt:
            break
        except Exception as e:
            print(f"error: {e}")


async def main():
    if len(sys.argv) < 2:
        print("usage: python vts_test.py <command> [options]")
        print("commands:")
        print("  connect [host] [port] - test connection")
        print("  full [host] [port] - run all tests")
        print("  interactive [host] [port] - interactive mode")
        return
    
    command = sys.argv[1]
    host = sys.argv[2] if len(sys.argv) > 2 else "localhost"
    port = int(sys.argv[3]) if len(sys.argv) > 3 else 8001
    
    if command == "connect":
        client = await test_connection(host, port)
        if client:
            await client.disconnect()
    
    elif command == "full":
        client = await test_connection(host, port)
        if client:
            await test_model_info(client)
            await test_hotkeys(client)
            await test_hotkey_trigger(client)
            await test_parameter_control(client)
            await test_statistics(client)
            await client.disconnect()
    
    elif command == "interactive":
        client = await test_connection(host, port)
        if client:
            await interactive_mode(client)
            await client.disconnect()
    
    else:
        print(f"unknown command: {command}")


if __name__ == "__main__":
    asyncio.run(main())