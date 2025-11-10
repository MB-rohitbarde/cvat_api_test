import requests
import json
import os
import time

# ⚙️ Base config
BASE_URL = "http://localhost:8090/api"
TOKEN_FILE = "token.txt"  # token will be stored here


def get_saved_token():
    """Read token from file if exists"""
    if os.path.exists(TOKEN_FILE):
        with open(TOKEN_FILE, "r") as f:
            token = f.read().strip()
            if token:
                return token
    return None


def save_token(token):
    """Save token to file"""
    with open(TOKEN_FILE, "w") as f:
        f.write(token)


def login():
    """Login to CVAT and get token dynamically"""
    print("🔐 Please login to CVAT (first time only)")
    username = input("Enter username: ").strip()
    password = input("Enter password: ").strip()

    url = f"{BASE_URL}/auth/login"
    payload = {"username": username, "password": password}

    try:
        res = requests.post(url, json=payload)
        if res.status_code == 200:
            data = res.json()
            token = data.get("key")
            if token:
                print("✅ Login successful! Token saved for next time.")
                save_token(token)
                return token
            else:
                print("⚠️ Token not found in response.")
                print(res.text)
        else:
            print(f"❌ Login failed ({res.status_code}): {res.text}")
    except Exception as e:
        print(f"⚠️ Error during login: {e}")

    return None


def upload_dataset_for_task(token, payload):
    """Create new task and upload dataset"""
    headers = {
        "Authorization": f"Token {token}",
        "Content-Type": "application/json"
    }

    print("🛠 Creating new task...")
    create_task_url = f"{BASE_URL}/tasks/"
    create_task_res = requests.post(create_task_url, headers=headers, json=payload)

    if create_task_res.status_code != 201:
        print(f"❌ Failed to create task ({create_task_res.status_code})")
        print(create_task_res.text)
        return

    task_id = create_task_res.json().get("id")
    print(f"✅ Task created successfully with ID: {task_id}")

    upload_dataset_to_existing_task(token, task_id)


def upload_dataset_to_existing_task(token, task_id=None):
    """Upload images/videos to an existing task"""
    if not task_id:
        task_id = input("📝 Enter existing Task ID: ").strip()

    folder_path = input("📁 Enter folder path containing images/videos: ").strip()
    if not os.path.exists(folder_path):
        print("❌ Folder not found!")
        return

    all_files = [f for f in os.listdir(folder_path) if os.path.isfile(os.path.join(folder_path, f))]
    if not all_files:
        print("⚠️ No files found in this folder.")
        return

    upload_url = f"{BASE_URL}/tasks/{task_id}/data"
    headers = {"Authorization": f"Token {token}"}

    print(f"🚀 Uploading {len(all_files)} files to task ID {task_id}...\n")

    for idx, file_name in enumerate(all_files, start=1):
        file_path = os.path.join(folder_path, file_name)
        mime_type = "video/mp4" if file_name.lower().endswith(".mp4") else "image/jpeg"

        print(f"📤 [{idx}/{len(all_files)}] Uploading '{file_name}' ...", end=" ")

        with open(file_path, "rb") as f:
            files = {"client_files[0]": (file_name, f, mime_type)}
            data = {"image_quality": "70"}
            response = requests.post(upload_url, headers=headers, files=files, data=data)

        if response.status_code in [202, 201]:
            print("✅ Done")
        else:
            print(f"❌ Failed ({response.status_code})")
            try:
                print(json.dumps(response.json(), indent=2))
            except:
                print(response.text)
        time.sleep(0.3)

    print("\n🎯 Upload completed. CVAT is now processing your dataset.")


def rename_entity(token, entity_type):
    """Rename a task or project"""
    entity_id = input(f"Enter {entity_type} ID to rename: ").strip()
    new_name = input(f"Enter new name for {entity_type}: ").strip()

    url = f"{BASE_URL}/{entity_type}s/{entity_id}"
    headers = {"Authorization": f"Token {token}", "Content-Type": "application/json"}

    # ✅ Step 1: Verify entity exists
    check_res = requests.get(url, headers=headers)
    if check_res.status_code != 200:
        print(f"❌ {entity_type.capitalize()} with ID {entity_id} not found ({check_res.status_code}).")
        return

    old_name = check_res.json().get("name", "Unknown")

    # ✅ Step 2: Send PATCH to rename
    patch_payload = {"name": new_name}
    patch_res = requests.patch(url, headers=headers, json=patch_payload)

    if patch_res.status_code == 200:
        print(f"✅ {entity_type.capitalize()} renamed successfully:")
        print(f"   Old name: {old_name}")
        print(f"   New name: {new_name}")
    else:
        print(f"❌ Failed to rename {entity_type} ({patch_res.status_code})")
        print(patch_res.text)


def handle_patch_method(token):
    """Handle PATCH specific actions"""
    print("\n🔧 PATCH Options:")
    print("1️⃣  Rename Task")
    print("2️⃣  Rename Project")
    print("3️⃣  Custom PATCH request")

    choice = input("Select an option (1-3): ").strip()

    if choice == "1":
        rename_entity(token, "task")
    elif choice == "2":
        rename_entity(token, "project")
    elif choice == "3":
        endpoint = input("Enter endpoint (e.g. /tasks/1): ").strip()
        payload_str = input("Enter JSON payload: ").strip()
        try:
            payload = json.loads(payload_str)
        except json.JSONDecodeError:
            print("⚠️ Invalid JSON format.")
            return

        url = f"{BASE_URL}{endpoint}"
        headers = {"Authorization": f"Token {token}", "Content-Type": "application/json"}
        res = requests.patch(url, headers=headers, json=payload)

        print(f"📡 Status Code: {res.status_code}")
        try:
            print(json.dumps(res.json(), indent=2))
        except:
            print(res.text)
    else:
        print("⚠️ Invalid option.")


def cvat_api_wrapper():
    print("🔹 CVAT API Wrapper")
    print("Supported Methods: GET, POST, PUT, PATCH, DELETE")
    print("-" * 60)

    token = get_saved_token()

    if token:
        print("✅ Using saved token...")
    else:
        token = login()
        if not token:
            print("❌ Cannot continue without a valid token.")
            return

    method = input("Enter method (GET/POST/PUT/PATCH/DELETE): ").strip().upper()

    # Special PATCH handler
    if method == "PATCH":
        handle_patch_method(token)
        return

    endpoint = input("Enter endpoint (e.g. /projects/ or /tasks/1): ").strip()

    headers = {
        "Authorization": f"Token {token}",
        "Content-Type": "application/json"
    }

    payload = None
    if method in ["POST", "PUT"]:
        print("\nEnter payload in JSON format (or press Enter to skip):")
        payload_str = input().strip()
        if payload_str:
            try:
                payload = json.loads(payload_str)
            except json.JSONDecodeError:
                print("⚠️ Invalid JSON! Please check your syntax.")
                return

    url = f"{BASE_URL}{endpoint}"

    # Special case — Upload dataset
    if method == "POST" and endpoint.startswith("/tasks"):
        choice = input("📦 Do you want to (1) create a new task or (2) upload to existing task? Enter 1 or 2: ").strip()
        if choice == "1":
            upload_dataset_for_task(token, payload)
            return
        elif choice == "2":
            upload_dataset_to_existing_task(token)
            return

    try:
        print(f"\n➡️ Sending {method} request to: {url}")
        response = requests.request(method, url, headers=headers, json=payload)
        print(f"📡 Status Code: {response.status_code}")

        try:
            print(json.dumps(response.json(), indent=2))
        except ValueError:
            print(response.text)

        if response.status_code == 401:
            print("⚠️ Token expired! Logging in again...")
            token = login()
            if token:
                print("🔁 Retrying request...")
                headers["Authorization"] = f"Token {token}"
                response = requests.request(method, url, headers=headers, json=payload)
                print(json.dumps(response.json(), indent=2))
        elif response.ok:
            print("✅ Request successful!")
        else:
            print("❌ Request failed.")

    except requests.exceptions.RequestException as e:
        print(f"❌ Error: {e}")
        if hasattr(e, "response") and e.response is not None:
            print("Response:", e.response.text)


if __name__ == "__main__":
    cvat_api_wrapper()
