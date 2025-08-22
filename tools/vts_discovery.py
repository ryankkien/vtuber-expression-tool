#!/usr/bin/env python3

import asyncio
import json
from pathlib import Path
import sys

# add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.vts.client import VTubeStudioClient
from src.llm.expression_mapper import ExpressionMapper


async def discover_all_vts_capabilities():
    print("=== vtubestudio capability discovery ===")
    
    client = VTubeStudioClient()
    mapper = ExpressionMapper()
    
    try:
        print("connecting to vtubestudio...")
        if not await client.connect():
            print("✗ connection failed")
            return
        
        print("authenticating...")
        if not await client.authenticate():
            print("✗ authentication failed")
            return
        
        print("✓ connected and authenticated")
        print()
        
        # discover everything
        await mapper.update_from_vts(client)
        
        # display results
        print("\n=== discovered capabilities ===")
        
        # hotkeys
        print(f"\nhotkeys ({len(mapper.available_hotkeys)}):")
        for i, hotkey in enumerate(mapper.available_hotkeys[:20]):  # show first 20
            print(f"  {hotkey}")
        if len(mapper.available_hotkeys) > 20:
            print(f"  ... and {len(mapper.available_hotkeys) - 20} more")
        
        # expressions
        if hasattr(mapper, 'available_expressions'):
            print(f"\nexpressions ({len(mapper.available_expressions)}):")
            for expr in mapper.available_expressions[:15]:  # show first 15
                print(f"  {expr}")
            if len(mapper.available_expressions) > 15:
                print(f"  ... and {len(mapper.available_expressions) - 15} more")
        
        # parameters
        if hasattr(mapper, 'available_parameters'):
            print(f"\nparameters ({len(mapper.available_parameters)}):")
            for param in mapper.available_parameters[:15]:  # show first 15
                print(f"  {param}")
            if len(mapper.available_parameters) > 15:
                print(f"  ... and {len(mapper.available_parameters) - 15} more")
        
        # auto-mapped emotions
        emotion_mappings = mapper.expressions.get('emotion_mappings', {})
        if emotion_mappings:
            print(f"\nauto-mapped emotions ({len(emotion_mappings)}):")
            for emotion, config in emotion_mappings.items():
                if 'hotkey_id' in config:
                    print(f"  {emotion} → {config['hotkey_id']}")
                elif 'expression_file' in config:
                    print(f"  {emotion} → {config['expression_file']}")
        
        print(f"\n✓ discovery complete! saved to config/discovered_expressions.json")
        
    except Exception as e:
        print(f"✗ error during discovery: {e}")
    
    finally:
        await client.disconnect()


async def test_expression_activation():
    print("\n=== expression activation test ===")
    
    client = VTubeStudioClient()
    
    try:
        if not await client.connect() or not await client.authenticate():
            print("connection/auth failed")
            return
        
        expressions = await client.get_expressions()
        if not expressions:
            print("no expressions found")
            return
        
        # test activating first expression
        first_expr = expressions[0]
        expr_file = first_expr.get('file', '')
        
        print(f"testing expression: {expr_file}")
        
        # activate for 2 seconds
        await client.activate_expression(expr_file, True)
        print("✓ expression activated")
        
        await asyncio.sleep(2)
        
        await client.activate_expression(expr_file, False)
        print("✓ expression deactivated")
        
    except Exception as e:
        print(f"error during expression test: {e}")
    
    finally:
        await client.disconnect()


async def main():
    if len(sys.argv) < 2:
        print("usage: python vts_discovery.py <command>")
        print("commands:")
        print("  discover - discover all vts capabilities")
        print("  test-expr - test expression activation")
        return
    
    command = sys.argv[1]
    
    if command == "discover":
        await discover_all_vts_capabilities()
    elif command == "test-expr":
        await test_expression_activation()
    else:
        print(f"unknown command: {command}")


if __name__ == "__main__":
    asyncio.run(main())