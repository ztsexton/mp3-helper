# YouTube to MP3 Downloader

A web application that allows authenticated users to download YouTube videos as MP3 files using Firebase authentication.

## Features

- Firebase Google Sign-In authentication
- YouTube video to MP3 conversion using yt-dlp
- FastAPI backend with Python
- Simple HTML/JavaScript frontend
- Docker containerization

## Prerequisites

- Docker and Docker Compose
- Firebase project with authentication enabled
- Firebase service account credentials

## Local Development

1. **Set up Firebase credentials:**
   ```bash
   # Copy your Firebase service account JSON to secrets/
   cp /path/to/your-firebase-credentials.json secrets/firebase-credentials.json
   ```

2. **Configure local development (optional):**
   ```bash
   # If your credentials file has a different name
   cp docker-compose.override.yml.example docker-compose.override.yml
   # Edit docker-compose.override.yml to update FIREBASE_CREDENTIALS_FILE
   ```

3. **Update Firebase config in the frontend:**
   Edit `app/templates/index.html` and update the `firebaseConfig` object with your Firebase project details:
   ```javascript
   const firebaseConfig = {
     apiKey: "your-api-key",
     authDomain: "your-project.firebaseapp.com",
     projectId: "your-project-id",
     appId: "your-app-id",
   };
   ```

4. **Build and run:**
   ```bash
   docker-compose up --build
   ```

5. **Access the application:**
   Open http://localhost:8000 in your browser

## Production Deployment

### Kubernetes with ArgoCD

1. **Create Kubernetes secret for Firebase credentials:**
   ```bash
   kubectl create secret generic firebase-credentials \
     --from-file=firebase-credentials.json=/path/to/your-credentials.json \
     -n your-namespace
   ```

2. **Deploy with Kubernetes manifests:**
   ```yaml
   apiVersion: apps/v1
   kind: Deployment
   metadata:
     name: yt-dlp-web
   spec:
     replicas: 2
     selector:
       matchLabels:
         app: yt-dlp-web
     template:
       metadata:
         labels:
           app: yt-dlp-web
       spec:
         containers:
         - name: web
           image: your-registry/yt-dlp-web:latest
           ports:
           - containerPort: 8000
           env:
           - name: FIREBASE_CREDENTIALS_FILE
             value: /secrets/firebase-credentials.json
           volumeMounts:
           - name: firebase-secret
             mountPath: /secrets
             readOnly: true
         volumes:
         - name: firebase-secret
           secret:
             secretName: firebase-credentials
   ```

3. **Configure ArgoCD application:**
   ```yaml
   apiVersion: argoproj.io/v1alpha1
   kind: Application
   metadata:
     name: yt-dlp-web
     namespace: argocd
   spec:
     project: default
     source:
       repoURL: https://github.com/your-org/yt-helper
       targetRevision: main
       path: k8s
     destination:
       server: https://kubernetes.default.svc
       namespace: your-namespace
     syncPolicy:
       automated:
         prune: true
         selfHeal: true
   ```

### Terraform Setup

Example Terraform configuration for creating the Kubernetes secret:

```hcl
# secrets.tf
resource "kubernetes_secret" "firebase_credentials" {
  metadata {
    name      = "firebase-credentials"
    namespace = var.namespace
  }

  data = {
    "firebase-credentials.json" = file("${path.module}/secrets/firebase-credentials.json")
  }

  type = "Opaque"
}

# Or use an external secrets operator
resource "kubernetes_manifest" "external_secret" {
  manifest = {
    apiVersion = "external-secrets.io/v1beta1"
    kind       = "ExternalSecret"
    metadata = {
      name      = "firebase-credentials"
      namespace = var.namespace
    }
    spec = {
      refreshInterval = "1h"
      secretStoreRef = {
        name = "aws-secrets-manager"  # or vault, gcp, etc.
        kind = "SecretStore"
      }
      target = {
        name = "firebase-credentials"
      }
      data = [
        {
          secretKey = "firebase-credentials.json"
          remoteRef = {
            key = "prod/firebase/credentials"
          }
        }
      ]
    }
  }
}
```

## Security Notes

- **Never commit secrets to git** - The `.gitignore` is configured to exclude `secrets/` and all `.json` files
- Store Firebase credentials in a secure secrets manager (AWS Secrets Manager, HashiCorp Vault, etc.)
- Use Kubernetes secrets or external secrets operator for production deployments
- Consider using workload identity or IAM roles instead of service account keys when possible

## Project Structure

```
yt-helper/
├── app/
│   ├── main.py              # FastAPI application
│   └── templates/
│       └── index.html       # Frontend HTML/JS
├── secrets/
│   ├── .gitkeep
│   └── firebase-credentials.json.example
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── README.md
```

## Environment Variables

- `FIREBASE_CREDENTIALS_FILE` - Path to Firebase service account JSON file (default: `/secrets/firebase-credentials.json`)

## Building for Production

```bash
# Build Docker image
docker build -t your-registry/yt-dlp-web:latest .

# Push to registry
docker push your-registry/yt-dlp-web:latest
```

## License

MIT
