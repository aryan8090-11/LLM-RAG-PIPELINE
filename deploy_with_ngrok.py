"""Deploy RAG Pipeline using Ngrok for instant web access"""

import subprocess
import time
import requests
import json
import os

def install_ngrok():
    """Install ngrok if not already installed"""
    print("🔧 Setting up Ngrok...")
    
    # Check if ngrok is already installed
    try:
        result = subprocess.run(['ngrok', 'version'], capture_output=True, text=True)
        if result.returncode == 0:
            print("✅ Ngrok is already installed")
            return True
    except FileNotFoundError:
        pass
    
    print("📥 Installing Ngrok...")
    
    # Download and install ngrok
    try:
        # For Windows, download ngrok
        import urllib.request
        import zipfile
        
        print("Downloading ngrok...")
        urllib.request.urlretrieve(
            "https://bin.equinox.io/c/bNyj1mQVY4c/ngrok-v3-stable-windows-amd64.zip",
            "ngrok.zip"
        )
        
        print("Extracting ngrok...")
        with zipfile.ZipFile("ngrok.zip", 'r') as zip_ref:
            zip_ref.extractall(".")
        
        os.remove("ngrok.zip")
        print("✅ Ngrok installed successfully")
        return True
        
    except Exception as e:
        print(f"❌ Failed to install ngrok automatically: {e}")
        print("\n📋 Manual Installation Steps:")
        print("1. Go to https://ngrok.com/download")
        print("2. Download ngrok for Windows")
        print("3. Extract ngrok.exe to this folder")
        print("4. Run this script again")
        return False

def setup_ngrok_auth():
    """Setup ngrok authentication"""
    print("\n🔑 Setting up Ngrok Authentication...")
    print("1. Go to https://dashboard.ngrok.com/get-started/your-authtoken")
    print("2. Sign up for a free account if you don't have one")
    print("3. Copy your authtoken")
    
    authtoken = input("\n📝 Paste your ngrok authtoken here: ").strip()
    
    if authtoken:
        try:
            result = subprocess.run(['ngrok', 'config', 'add-authtoken', authtoken], 
                                  capture_output=True, text=True)
            if result.returncode == 0:
                print("✅ Ngrok authentication configured")
                return True
            else:
                print(f"❌ Failed to configure authtoken: {result.stderr}")
                return False
        except Exception as e:
            print(f"❌ Error configuring authtoken: {e}")
            return False
    else:
        print("❌ No authtoken provided")
        return False

def start_rag_server():
    """Start the RAG server in background"""
    print("\n🚀 Starting RAG Pipeline server...")
    
    try:
        # Start the server in background
        process = subprocess.Popen([
            'python', 'run_simple.py'
        ], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        
        # Wait a bit for server to start
        time.sleep(5)
        
        # Check if server is running
        try:
            response = requests.get('http://localhost:8000/health', timeout=5)
            if response.status_code == 200:
                print("✅ RAG Pipeline server is running on localhost:8000")
                return process
            else:
                print("❌ Server started but not responding correctly")
                return None
        except requests.exceptions.RequestException:
            print("❌ Server is not responding")
            return None
            
    except Exception as e:
        print(f"❌ Failed to start server: {e}")
        return None

def start_ngrok_tunnel():
    """Start ngrok tunnel"""
    print("\n🌐 Creating public tunnel with Ngrok...")
    
    try:
        # Start ngrok tunnel
        process = subprocess.Popen([
            'ngrok', 'http', '8000', '--log=stdout'
        ], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        
        # Wait for ngrok to start
        time.sleep(3)
        
        # Get the public URL from ngrok API
        try:
            response = requests.get('http://localhost:4040/api/tunnels')
            if response.status_code == 200:
                tunnels = response.json()['tunnels']
                if tunnels:
                    public_url = tunnels[0]['public_url']
                    print(f"🎉 SUCCESS! Your RAG Pipeline is now live at:")
                    print(f"🔗 {public_url}")
                    print(f"\n📱 You can access it from anywhere in the world!")
                    print(f"📊 API Documentation: {public_url}/docs")
                    print(f"🔍 Health Check: {public_url}/health")
                    return process, public_url
                else:
                    print("❌ No tunnels found")
                    return None, None
            else:
                print("❌ Could not get tunnel information")
                return None, None
                
        except requests.exceptions.RequestException as e:
            print(f"❌ Could not connect to ngrok API: {e}")
            return None, None
            
    except Exception as e:
        print(f"❌ Failed to start ngrok: {e}")
        return None, None

def main():
    print("🌐 Deploy RAG Pipeline to Web with Ngrok")
    print("=" * 50)
    
    # Step 1: Install ngrok
    if not install_ngrok():
        return
    
    # Step 2: Setup authentication
    if not setup_ngrok_auth():
        return
    
    # Step 3: Start RAG server
    server_process = start_rag_server()
    if not server_process:
        return
    
    # Step 4: Start ngrok tunnel
    ngrok_process, public_url = start_ngrok_tunnel()
    if not ngrok_process or not public_url:
        server_process.terminate()
        return
    
    print("\n" + "="*60)
    print("🎉 DEPLOYMENT SUCCESSFUL!")
    print("="*60)
    print(f"🔗 Public URL: {public_url}")
    print(f"📱 Mobile friendly: Yes")
    print(f"🌍 Global access: Yes")
    print(f"🔒 HTTPS enabled: Yes")
    print("="*60)
    
    print("\n💡 Usage Instructions:")
    print(f"1. Visit: {public_url}")
    print("2. Upload your documents")
    print("3. Ask questions about your content")
    print("4. Share the link with others!")
    
    print("\n⚠️  Important Notes:")
    print("- Keep this terminal window open")
    print("- Free ngrok has 2-hour session limit")
    print("- URL will change when you restart")
    print("- For permanent URL, upgrade to ngrok Pro")
    
    try:
        print("\n🔄 Press Ctrl+C to stop the deployment")
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n🛑 Stopping deployment...")
        ngrok_process.terminate()
        server_process.terminate()
        print("✅ Deployment stopped")

if __name__ == "__main__":
    main()