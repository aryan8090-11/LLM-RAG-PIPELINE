# 🚀 Deploy RAG Pipeline to Render - Complete Guide

## 📋 **Prerequisites**
- GitHub account
- Render account (free tier available)
- Your RAG Pipeline code ready

## 🎯 **Step-by-Step Deployment**

### **Step 1: Prepare Your Code**

✅ **Files already created for you:**
- `render.yaml` - Render configuration
- `Procfile` - Process configuration  
- `requirements-render.txt` - Simplified dependencies
- Modified `run_simple.py` - Works with Render's PORT environment

### **Step 2: Create GitHub Repository**

1. **Go to GitHub.com** and create a new repository
   - Repository name: `rag-pipeline` (or any name you prefer)
   - Make it **Public** (required for free Render tier)
   - Don't initialize with README (we'll push existing code)

2. **Push your code to GitHub:**
   ```bash
   # In your project directory (c:\Users\hp\OneDrive\Desktop\llm)
   git init
   git add .
   git commit -m "Initial commit - RAG Pipeline for Render"
   git branch -M main
   git remote add origin https://github.com/YOUR_USERNAME/rag-pipeline.git
   git push -u origin main
   ```

   **Replace `YOUR_USERNAME` with your actual GitHub username**

### **Step 3: Deploy to Render**

1. **Go to Render.com** and sign up/login
2. **Click "New +"** → **"Web Service"**
3. **Connect your GitHub repository:**
   - Select "Build and deploy from a Git repository"
   - Click "Connect" next to your `rag-pipeline` repository
4. **Configure the service:**
   - **Name**: `rag-pipeline` (or your preferred name)
   - **Environment**: `Python 3`
   - **Build Command**: `pip install -r requirements-render.txt`
   - **Start Command**: `uvicorn run_simple:app --host 0.0.0.0 --port $PORT`
   - **Plan**: Select **Free** (sufficient for testing)

5. **Click "Create Web Service"**

### **Step 4: Wait for Deployment**

- Render will automatically build and deploy your app
- This takes 5-10 minutes for the first deployment
- You'll see build logs in real-time
- Once complete, you'll get a live URL like: `https://rag-pipeline-xyz.onrender.com`

## 🎉 **Your Live RAG Pipeline**

Once deployed, your RAG Pipeline will be available at:
- **Main Interface**: `https://your-app-name.onrender.com/`
- **API Docs**: `https://your-app-name.onrender.com/docs`
- **Health Check**: `https://your-app-name.onrender.com/health`

## 🔧 **Alternative: Quick Deploy Button**

If you want to make it even easier, you can create a one-click deploy:

1. Add this to your GitHub repository's README.md:
   ```markdown
   [![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/YOUR_USERNAME/rag-pipeline)
   ```

## 📱 **Features Available on Live Site**

✅ **Document Upload**: Upload PDF, DOCX, TXT, MD files
✅ **Question Answering**: Ask questions about uploaded documents  
✅ **Resume Analysis**: Perfect for resume-based Q&A
✅ **Mobile Friendly**: Works on phones and tablets
✅ **HTTPS Secure**: Automatic SSL certificate
✅ **Global Access**: Available worldwide

## 🎯 **Test Your Deployment**

Once live, test these features:

1. **Upload a document** (your resume works great!)
2. **Ask questions** like:
   - "What is my name?"
   - "What degree do I have?"
   - "What are my technical skills?"
   - "What is my email address?"

## ⚠️ **Important Notes**

### **Free Tier Limitations:**
- **Sleep after 15 minutes** of inactivity (wakes up automatically)
- **750 hours/month** (sufficient for personal use)
- **No persistent storage** (database resets on restart)

### **For Production Use:**
- Upgrade to **Starter Plan** ($7/month) for:
  - No sleep
  - Persistent storage
  - Custom domains
  - Better performance

## 🔄 **Updating Your Deployment**

To update your live site:
1. Make changes to your code locally
2. Push to GitHub: `git push origin main`
3. Render automatically redeploys (takes 2-3 minutes)

## 🌐 **Sharing Your RAG Pipeline**

Once deployed, you can:
- **Share the URL** with anyone
- **Embed in your portfolio** 
- **Use for demonstrations**
- **Access from any device**

## 🛠️ **Troubleshooting**

### **Build Fails:**
- Check the build logs in Render dashboard
- Ensure all files are committed to GitHub
- Verify `requirements-render.txt` is correct

### **App Won't Start:**
- Check the service logs in Render
- Ensure `run_simple.py` is in the root directory
- Verify the start command is correct

### **Database Issues:**
- Free tier has no persistent storage
- Data resets when app restarts
- For persistent data, upgrade to paid plan

## 🎯 **Next Steps**

1. **Deploy now** following the steps above
2. **Test thoroughly** with your documents
3. **Share your live URL** with others
4. **Consider upgrading** for production use

## 📞 **Support**

If you encounter issues:
- Check Render's documentation
- Review the build/service logs
- Ensure your GitHub repository is public
- Verify all required files are present

---

**🎉 Ready to deploy? Follow the steps above and you'll have your RAG Pipeline live on the web in 15 minutes!**