#!/usr/bin/env python3

import sys
import asyncio
from pathlib import Path

# add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from vts.client import VTubeStudioClient

async def test_expression_triggering():
    print("=== testing expression triggering ===")
    
    client = VTubeStudioClient()
    
    try:
        if not await client.connect():
            print("[ERROR] could not connect to vtubestudio")
            return
        
        if not await client.authenticate():
            print("[ERROR] could not authenticate with vtubestudio")
            return
        
        print("[OK] connected to vtubestudio")
        
        # get available expressions
        expressions = await client.get_expressions()
        print(f"available expressions: {[e.get('file', '') for e in expressions]}")
        
        # test each emotion
        emotions_to_test = ['happy', 'sad', 'angry', 'surprised']
        
        for emotion in emotions_to_test:
            print(f"\ntesting emotion: {emotion}")
            success = await client.trigger_expression_by_emotion(emotion)
            
            if success:
                print(f"[SUCCESS] triggered expression for {emotion}")
            else:
                print(f"[FAILED] no expression found for {emotion}")
            
            await asyncio.sleep(3)  # wait between expressions
        
        print("\ntest complete")
        
    except Exception as e:
        print(f"[ERROR] {e}")
    
    finally:
        await client.disconnect()

if __name__ == "__main__":
    asyncio.run(test_expression_triggering())