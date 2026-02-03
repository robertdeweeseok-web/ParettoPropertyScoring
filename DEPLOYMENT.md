# Paretto Deployment Guide

This guide walks you through deploying Paretto to production using **Vercel** (frontend) and **Railway** (backend).

**Timeline**: ~50-60 minutes

---

## Architecture Overview

```
User Browser
    ↓
Vercel (Frontend)
https://paretto.vercel.app
    ↓ API calls
Railway (Backend)
https://your-app.up.railway.app
    ↓
Railway Volume (Persistent Storage)
├── presets.db (SQLite database)
└── uploads/ (CSV files)
```

---

## Prerequisites

- GitHub account
- This repository pushed to GitHub
- Vercel account (sign up at https://vercel.com)
- Railway account (sign up at https://railway.app)

---

## Part 1: Deploy Backend to Railway

### Step 1: Create Railway Project

1. Go to https://railway.app
2. Click **Sign up with GitHub** (or Log in if you have an account)
3. Click **New Project**
4. Select **Deploy from GitHub repo**
5. Authorize Railway to access your GitHub repositories
6. Select your **Property Scoring Tool** repository

### Step 2: Configure Service

1. Railway will detect your repository
2. Click **Add Service** → **GitHub Repo**
3. In the service settings, set:
   - **Root Directory**: `backend`
   - Railway will auto-detect the Dockerfile

### Step 3: Add Persistent Volume

**Important**: This persists your database and uploaded files across deployments.

1. In your Railway service, go to the **Volumes** tab
2. Click **+ Add Volume**
3. Set **Mount Path**: `/app/data`
4. Click **Add**

### Step 4: Configure Environment Variables

1. Go to the **Variables** tab in your Railway service
2. Click **+ New Variable** and add each of the following:

```bash
DATABASE_PATH=/app/data/presets.db
UPLOAD_DIR=/app/data/uploads
CORS_ORIGINS=https://paretto.vercel.app,https://*.vercel.app
PYTHONUNBUFFERED=1
MAX_FILE_SIZE=10485760
MAX_ROWS=2000
```

**Note**: We're setting CORS to allow Vercel. You'll update this with your actual Vercel URL later.

### Step 5: Deploy Backend

1. Railway will automatically start building and deploying (takes 2-3 minutes)
2. Wait for the deployment to complete
3. Once deployed, click **Settings** → **Networking** → **Generate Domain**
4. Copy your Railway URL (e.g., `https://your-app.up.railway.app`)
5. **Save this URL** - you'll need it for the frontend

### Step 6: Verify Backend is Running

1. Open your Railway URL in a browser: `https://your-app.up.railway.app`
2. You should see: `{"status": "healthy", "version": "1.0.0"}`
3. Test the health endpoint: `https://your-app.up.railway.app/api/health`
4. Should return: `{"status": "healthy"}`

If you see these responses, your backend is live!

---

## Part 2: Deploy Frontend to Vercel

### Step 1: Create Vercel Project

1. Go to https://vercel.com
2. Click **Sign Up** (use GitHub login)
3. Click **Add New...** → **Project**
4. Click **Import Git Repository**
5. Find and select your **Property Scoring Tool** repository
6. Click **Import**

### Step 2: Configure Build Settings

Vercel should auto-detect Next.js settings:

- **Framework Preset**: Next.js ✓
- **Root Directory**: `frontend`
- **Build Command**: `npm run build` (auto-detected)
- **Output Directory**: `.next` (auto-detected)

### Step 3: Set Environment Variable

1. Scroll down to **Environment Variables**
2. Add the following variable:

```bash
NEXT_PUBLIC_API_URL=https://your-app.up.railway.app
```

**Replace** `your-app.up.railway.app` with your actual Railway URL from Part 1, Step 5.

3. Make sure it's set for **Production**, **Preview**, and **Development**

### Step 4: Deploy Frontend

1. Click **Deploy**
2. Vercel will build and deploy your frontend (takes 1-2 minutes)
3. Once complete, Vercel will show your live URL (e.g., `https://paretto.vercel.app`)
4. Click **Visit** to open your app

---

## Part 3: Update Backend CORS

Now that you have your Vercel URL, update the backend to allow requests from it:

1. Return to your **Railway dashboard**
2. Go to your backend service → **Variables** tab
3. Find the `CORS_ORIGINS` variable
4. Update it to include your actual Vercel URL:

```bash
CORS_ORIGINS=https://paretto.vercel.app,https://paretto-git-*.vercel.app
```

Replace `paretto` with your actual Vercel project name. The wildcard `*` allows preview deployments from Git branches.

5. Railway will automatically redeploy with the new settings (takes ~1 minute)

---

## Verification & Testing

### Test the Complete Flow

1. **Open your Vercel URL** (e.g., `https://paretto.vercel.app`)
2. **Verify the title**: Should say "Paretto (Grunt #7)"
3. **Open browser DevTools** (F12) → Console tab
   - Should see no CORS errors
   - Should see no red error messages

### Upload Test

1. **Click the upload area** or drag a CSV file
2. Use a sample from the `Example input/` folder in this repo
3. **Verify upload succeeds**
4. **Check column mapping** - should show fuzzy matching suggestions
5. **Click Score Leads**
6. **Verify results** - should see scored leads with normalized 0-100 scores

### Filter Test

1. **Multi-select territories** - options should remain visible
2. **Multi-select lead types** - should filter correctly
3. **Verify counts update** as you change filters

### Export Test

1. **Click Export Road Warrior**
2. **Enter a filename**
3. **Download CSV**
4. **Open in Excel** - verify format matches Road Warrior requirements

### Database Test

1. **Create a new preset** (save your scoring configuration)
2. **Reload the page**
3. **Load the preset** - should persist across page reloads
4. This confirms the SQLite database is working on the Railway volume

---

## Troubleshooting

### CORS Errors in Browser Console

**Problem**: Console shows `CORS policy: No 'Access-Control-Allow-Origin' header`

**Solution**:
1. Check Railway `CORS_ORIGINS` variable includes your Vercel URL
2. Make sure there are no typos in the URL
3. Railway should auto-redeploy when you change variables
4. Clear browser cache and try again

### Backend Not Responding (502/503 errors)

**Problem**: Frontend shows "Network Error" or Railway URL doesn't load

**Solution**:
1. Check Railway service status - look for "Crashed" or "Building"
2. Click **View Logs** in Railway to see errors
3. Verify the volume is mounted at `/app/data`
4. Check that `PORT` environment variable is being used correctly

### File Upload Fails

**Problem**: Upload returns error or gets stuck

**Solution**:
1. Verify file size is under 10MB
2. Check Railway logs for disk space errors
3. Verify `MAX_FILE_SIZE=10485760` is set in Railway variables
4. Ensure CSV has fewer than 2000 rows (`MAX_ROWS=2000`)

### Database/Preset Errors

**Problem**: Presets don't save or cause errors

**Solution**:
1. Verify Railway volume is mounted at `/app/data` (check Volumes tab)
2. Check `DATABASE_PATH=/app/data/presets.db` points to the volume
3. Review Railway logs for SQLite permission errors
4. Volume should have write permissions (Railway handles this automatically)

---

## Costs & Free Tier Limits

### Railway Free Tier
- **Credit**: $5/month
- **Hours**: ~500 hours/month
- **Storage**: 500MB volume (included)
- **Note**: An always-on service uses ~720 hours/month, which exceeds the free tier

**Options**:
1. **Enable "Sleep on Idle"**: Service sleeps after 15 minutes of no activity (saves hours)
2. **Upgrade to Pro**: $5/month for more hours and better performance
3. **Monitor usage**: Check Railway dashboard to see actual hours used

### Vercel Free Tier
- **Bandwidth**: 100GB/month
- **Deployments**: Unlimited
- **Expected usage**: ~5GB/month (well within limits)

---

## Custom Domain (Optional)

### Add Custom Domain to Vercel

1. Go to your Vercel project → **Settings** → **Domains**
2. Enter your domain (e.g., `paretto.yourdomain.com`)
3. Follow Vercel's DNS configuration instructions
4. Vercel automatically provisions SSL certificate

### Add Custom Domain to Railway

1. Go to your Railway service → **Settings** → **Networking**
2. Click **Add Custom Domain**
3. Enter your domain (e.g., `api.yourdomain.com`)
4. Add the CNAME record to your DNS provider
5. Railway automatically provisions SSL certificate

### Update Environment Variables

After adding custom domains:

1. **Railway**: Update `CORS_ORIGINS` to include your custom frontend domain
2. **Vercel**: Update `NEXT_PUBLIC_API_URL` to your custom backend domain

---

## Monitoring & Maintenance

### Railway Logs

1. Go to your Railway service
2. Click **View Logs**
3. Monitor for errors, crashes, or unusual activity
4. Logs show the last 1000 lines (free tier)

### Vercel Analytics

1. Go to your Vercel project → **Analytics**
2. View traffic, performance metrics, and errors
3. Free tier includes basic analytics

### Database Backups

**Recommended**: Periodically back up your presets database

1. Install Railway CLI: `npm install -g @railway/cli`
2. Login: `railway login`
3. Download database: `railway volume download /app/data/presets.db`
4. Store backup safely (Dropbox, Google Drive, etc.)

---

## Updating the Deployment

### Deploy Code Changes

**Railway** (Backend):
1. Commit and push changes to GitHub
2. Railway auto-deploys on push (if webhook is enabled)
3. Or manually trigger: Click **Deploy** in Railway dashboard

**Vercel** (Frontend):
1. Commit and push changes to GitHub
2. Vercel auto-deploys on push
3. Or manually trigger: Click **Redeploy** in Vercel dashboard

### Change Environment Variables

**Railway**:
1. Go to **Variables** tab
2. Edit or add variables
3. Railway auto-redeploys after changes

**Vercel**:
1. Go to **Settings** → **Environment Variables**
2. Edit variables
3. Click **Redeploy** to apply changes

---

## Production Optimizations (Future)

### Performance
- **Upgrade Railway to Pro** ($5/month) for better CPU/memory
- **Add Redis caching** for frequently scored datasets
- **Switch to PostgreSQL** if SQLite becomes a bottleneck

### Monitoring
- **Add Sentry** for error tracking
- **Set up uptime monitoring** (UptimeRobot, Pingdom)
- **Enable Railway alerts** for crashes/errors

### Security
- **Add rate limiting** to prevent abuse
- **Enable HTTPS-only** (already handled by Railway/Vercel)
- **Regular dependency updates** (Dependabot, Renovate)

### Scaling
- **Monitor usage**: Track API request volume in Railway logs
- **Add horizontal scaling**: Railway Pro supports auto-scaling
- **CDN for assets**: Vercel already provides this

---

## Getting Help

- **Railway Discord**: https://discord.gg/railway
- **Vercel Support**: https://vercel.com/support
- **Check Logs**: Always start here for debugging
- **GitHub Issues**: Report bugs in this repository

---

## Summary Checklist

- [ ] Railway account created and project deployed
- [ ] Railway volume mounted at `/app/data`
- [ ] Railway environment variables configured
- [ ] Railway backend URL copied
- [ ] Vercel account created and project deployed
- [ ] Vercel environment variable `NEXT_PUBLIC_API_URL` set
- [ ] Railway `CORS_ORIGINS` updated with Vercel URL
- [ ] Backend health check passes (`/api/health`)
- [ ] Frontend loads without errors
- [ ] CSV upload and scoring tested
- [ ] Filters work correctly
- [ ] Road Warrior export downloads
- [ ] Preset save/load tested (database persistence)

**Your app is now live!**

Access it at: `https://[your-vercel-url]`
API at: `https://[your-railway-url]`
