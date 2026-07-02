---
name: ingress-nginx
description: Configure NGINX ingress controller for Kubernetes including annotations, TLS termination, rate limiting, and proxy settings. Use when setting up ingress routes, configuring SSL/TLS, adding authentication, or troubleshooting routing issues. Triggers for ingress configuration, load balancing, or traffic routing.
---

# ingress-nginx Skills

## Quick Reference

### Common Annotations

| Annotation | Purpose | Example |
|------------|---------|---------|
| `rewrite-target` | URL rewriting | `/$2` |
| `ssl-redirect` | Force HTTPS | `"true"` |
| `proxy-body-size` | Upload limit | `"50m"` |
| `proxy-read-timeout` | Backend timeout | `"300"` |
| `whitelist-source-range` | IP allowlist | `"10.0.0.0/8"` |

---

## Basic Ingress Configuration

### Simple HTTP Service

```yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: my-app
  annotations:
    kubernetes.io/ingress.class: nginx
spec:
  rules:
    - host: my-app.example.com
      http:
        paths:
          - path: /
            pathType: Prefix
            backend:
              service:
                name: my-app-svc
                port:
                  number: 80
```

### TLS Termination

```yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: my-app-tls
  annotations:
    kubernetes.io/ingress.class: nginx
    cert-manager.io/cluster-issuer: "letsencrypt-prod"
    nginx.ingress.kubernetes.io/ssl-redirect: "true"
spec:
  tls:
    - hosts:
        - my-app.example.com
      secretName: my-app-tls-secret
  rules:
    - host: my-app.example.com
      http:
        paths:
          - path: /
            pathType: Prefix
            backend:
              service:
                name: my-app-svc
                port:
                  number: 80
```

---

## URL Rewriting

### Path-Based Routing with Rewrite

```yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: api-gateway
  annotations:
    nginx.ingress.kubernetes.io/rewrite-target: /$2
    nginx.ingress.kubernetes.io/use-regex: "true"
spec:
  rules:
    - host: api.example.com
      http:
        paths:
          # /api/users/123 -> /123
          - path: /api/users(/|$)(.*)
            pathType: ImplementationSpecific
            backend:
              service:
                name: users-svc
                port:
                  number: 80
          # /api/orders/456 -> /456
          - path: /api/orders(/|$)(.*)
            pathType: ImplementationSpecific
            backend:
              service:
                name: orders-svc
                port:
                  number: 80
```

### Strip Prefix

```yaml
metadata:
  annotations:
    nginx.ingress.kubernetes.io/rewrite-target: /
spec:
  rules:
    - http:
        paths:
          # /myapp/foo -> /foo
          - path: /myapp
            pathType: Prefix
            backend:
              service:
                name: my-app
                port:
                  number: 80
```

---

## Rate Limiting

### Basic Rate Limiting

```yaml
metadata:
  annotations:
    nginx.ingress.kubernetes.io/limit-rps: "10"
    nginx.ingress.kubernetes.io/limit-connections: "5"
```

### Advanced Rate Limiting

```yaml
metadata:
  annotations:
    # 100 requests per minute
    nginx.ingress.kubernetes.io/limit-rpm: "100"
    # Burst allowance
    nginx.ingress.kubernetes.io/limit-burst-multiplier: "5"
    # Custom error response
    nginx.ingress.kubernetes.io/server-snippet: |
      limit_req_status 429;
```

---

## Proxy Settings

### Timeouts and Buffers

```yaml
metadata:
  annotations:
    # Timeouts
    nginx.ingress.kubernetes.io/proxy-connect-timeout: "60"
    nginx.ingress.kubernetes.io/proxy-read-timeout: "300"
    nginx.ingress.kubernetes.io/proxy-send-timeout: "300"

    # Body size
    nginx.ingress.kubernetes.io/proxy-body-size: "100m"

    # Buffering
    nginx.ingress.kubernetes.io/proxy-buffering: "on"
    nginx.ingress.kubernetes.io/proxy-buffer-size: "8k"
```

### WebSocket Support

```yaml
metadata:
  annotations:
    nginx.ingress.kubernetes.io/proxy-read-timeout: "3600"
    nginx.ingress.kubernetes.io/proxy-send-timeout: "3600"
    nginx.ingress.kubernetes.io/upstream-hash-by: "$remote_addr"
```

---

## Authentication

### Basic Auth

```bash
# Create htpasswd secret
htpasswd -c auth admin
kubectl create secret generic basic-auth --from-file=auth
```

```yaml
metadata:
  annotations:
    nginx.ingress.kubernetes.io/auth-type: basic
    nginx.ingress.kubernetes.io/auth-secret: basic-auth
    nginx.ingress.kubernetes.io/auth-realm: "Authentication Required"
```

### External Auth (OAuth Proxy)

```yaml
metadata:
  annotations:
    nginx.ingress.kubernetes.io/auth-url: "https://oauth.example.com/oauth2/auth"
    nginx.ingress.kubernetes.io/auth-signin: "https://oauth.example.com/oauth2/start?rd=$escaped_request_uri"
    nginx.ingress.kubernetes.io/auth-response-headers: "X-Auth-User, X-Auth-Email"
```

### Client Certificate (mTLS)

```yaml
metadata:
  annotations:
    nginx.ingress.kubernetes.io/auth-tls-verify-client: "on"
    nginx.ingress.kubernetes.io/auth-tls-secret: "my-namespace/ca-secret"
    nginx.ingress.kubernetes.io/auth-tls-verify-depth: "1"
```

---

## Security Headers

### Standard Security Headers

```yaml
metadata:
  annotations:
    nginx.ingress.kubernetes.io/configuration-snippet: |
      add_header X-Frame-Options "SAMEORIGIN" always;
      add_header X-Content-Type-Options "nosniff" always;
      add_header X-XSS-Protection "1; mode=block" always;
      add_header Strict-Transport-Security "max-age=31536000" always;
      add_header Content-Security-Policy "default-src 'self'" always;
```

### CORS Configuration

```yaml
metadata:
  annotations:
    nginx.ingress.kubernetes.io/enable-cors: "true"
    nginx.ingress.kubernetes.io/cors-allow-origin: "https://app.example.com"
    nginx.ingress.kubernetes.io/cors-allow-methods: "GET, POST, PUT, DELETE, OPTIONS"
    nginx.ingress.kubernetes.io/cors-allow-headers: "Authorization, Content-Type"
    nginx.ingress.kubernetes.io/cors-allow-credentials: "true"
```

---

## IP Allowlisting

### Whitelist Source IPs

```yaml
metadata:
  annotations:
    nginx.ingress.kubernetes.io/whitelist-source-range: "10.0.0.0/8,192.168.0.0/16"
```

### Block IPs with Custom Snippet

```yaml
metadata:
  annotations:
    nginx.ingress.kubernetes.io/server-snippet: |
      deny 1.2.3.4;
      deny 5.6.7.0/24;
      allow all;
```

---

## Troubleshooting Commands

### Check Ingress Status

```bash
# List all ingresses
kubectl get ingress -A

# Describe ingress
kubectl describe ingress my-app -n my-namespace

# Check ingress controller logs
kubectl logs -n ingress-nginx -l app.kubernetes.io/name=ingress-nginx

# Check generated nginx config
kubectl exec -n ingress-nginx deploy/ingress-nginx-controller -- \
  cat /etc/nginx/nginx.conf | grep -A 50 "my-app"
```

### Debug Routing

```bash
# Test backend connectivity
kubectl exec -n ingress-nginx deploy/ingress-nginx-controller -- \
  curl -v http://my-app-svc.my-namespace.svc.cluster.local

# Check upstream status
kubectl exec -n ingress-nginx deploy/ingress-nginx-controller -- \
  /nginx-ingress-controller --dump-config

# View access logs
kubectl logs -n ingress-nginx -l app.kubernetes.io/name=ingress-nginx -f
```

### Validate Configuration

```bash
# Test nginx config syntax
kubectl exec -n ingress-nginx deploy/ingress-nginx-controller -- \
  nginx -t

# Reload nginx
kubectl exec -n ingress-nginx deploy/ingress-nginx-controller -- \
  nginx -s reload
```

---

## Common Issues

| Issue | Cause | Solution |
|-------|-------|----------|
| 502 Bad Gateway | Backend not ready | Check service/pod status |
| 504 Gateway Timeout | Backend too slow | Increase proxy-read-timeout |
| 413 Entity Too Large | Body size limit | Increase proxy-body-size |
| 308 Redirect Loop | SSL redirect conflict | Check ssl-redirect annotation |
| No backend | Path not matched | Verify path and pathType |

---

## Best Practices

- **DO**: Use `pathType: Prefix` for most cases
- **DO**: Set appropriate timeouts for your backend
- **DO**: Enable SSL redirect in production
- **DO**: Use rate limiting for public APIs
- **DON'T**: Use `pathType: ImplementationSpecific` unless needed
- **DON'T**: Set unlimited body size
- **DON'T**: Expose admin endpoints without authentication

---

## Related Skills

- [cert-manager](../cert-manager/SKILL.md) - TLS certificates
- [eaa](../eaa/SKILL.md) - Enterprise access proxy

## Detailed References

See [INGRESS-NGINX-SPEC.md](/proposed-specs/INGRESS-NGINX-SPEC.md) for full specification.
