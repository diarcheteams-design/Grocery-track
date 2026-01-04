
import frida
import sys
import os
import time
import subprocess
import json

# Configuration
PACKAGE_NAMES = {
    "swiggy": "in.swiggy.android",
    "bigbasket": "com.bigbasket.mobileapp"
}

def adb_command(cmd):
    return subprocess.check_output(f"adb {cmd}", shell=True).decode()

def on_message(message, data):
    if message['type'] == 'send':
        payload = message['payload']
        if payload.get('type') == 'network_capture':
            # print(f"[*] Captured URL: {payload['url']}")
            try:
                # Try to output as a single line JSON for Node to parse
                print(json.dumps({
                    "url": payload['url'],
                    "data": json.loads(payload['body'])
                }))
                sys.stdout.flush()
            except:
                pass
    elif message['type'] == 'error':
        print(f"[-] Error: {message['stack']}")

def find_element_bounds(search_text):
    try:
        adb_command("shell uiautomator dump /sdcard/view.xml")
        xml_content = adb_command("shell cat /sdcard/view.xml")
        # Very simple regex-based XML parsing to find bounds
        import re
        pattern = f'text="{search_text}".*?bounds="\\[(\\d+),(\\d+)\\]\\[(\\d+),(\\d+)\\]"'
        match = re.search(pattern, xml_content, re.IGNORECASE)
        if not match:
            # Try content-desc
            pattern = f'content-desc="{search_text}".*?bounds="\\[(\\d+),(\\d+)\\]\\[(\\d+),(\\d+)\\]"'
            match = re.search(pattern, xml_content, re.IGNORECASE)
        
        if match:
            x1, y1, x2, y2 = map(int, match.groups())
            return (x1 + x2) // 2, (y1 + y2) // 2
    except:
        pass
    return None

def main():
    if len(sys.argv) < 3:
        print("Usage: python3 mobile_scraper.py <platform> <query>")
        sys.exit(1)

    platform = sys.argv[1].lower()
    query = sys.argv[2]
    package_name = PACKAGE_NAMES.get(platform)

    if not package_name:
        print(f"[-] Unknown platform: {platform}")
        sys.exit(1)

    print(f"[*] Starting search for '{query}' on {platform}...")

    # 1. Start Frida Server on device (if not started)
    try:
        adb_command("shell '/data/local/tmp/frida-server &' &")
        time.sleep(2)
    except:
        pass

    # 2. Launch the app
    adb_command(f"shell monkey -p {package_name} -c android.intent.category.LAUNCHER 1")
    time.sleep(8) # Apps take longer to load

    # 3. Attach Frida
    try:
        device = frida.get_usb_device()
        session = device.attach(package_name)
        
        with open("scripts/frida_agent.js", "r") as f:
            script_code = f.read()
            
        script = session.create_script(script_code)
        script.on('message', on_message)
        script.load()
        print("[+] Frida attached and agent loaded.")
    except Exception as e:
        print(f"[-] Failed to attach Frida: {e}")
        sys.exit(1)

    # 4. Perform UI Search via ADB
    print("[*] Performing UI Search...")
    
    # Try to find search bar dynamically
    search_pos = find_element_bounds("Search") or find_element_bounds("Instamart")
    
    if search_pos:
        print(f"[*] Found search bar at {search_pos}")
        adb_command(f"shell input tap {search_pos[0]} {search_pos[1]}")
    else:
        # Fallback to defaults
        if platform == "swiggy":
            adb_command("shell input tap 500 150") 
        elif platform == "bigbasket":
            adb_command("shell input tap 500 100") 

    time.sleep(1)
    adb_command(f"shell input text '{query.replace(' ', '%s')}'")
    time.sleep(1)
    adb_command("shell input keyevent 66") # Enter key

    # 5. Wait for traffic
    print("[*] Waiting for results...")
    time.sleep(15) 
    
    session.detach()
    print("[*] Finished.")

if __name__ == "__main__":
    main()
