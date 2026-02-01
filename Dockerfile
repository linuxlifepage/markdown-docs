# ==========================================================================
# S4Core Docs - Multi-stage Docker build
#
# Stage 1 (builder): installs Python dependencies and runs build.py to
#                     generate the static site into /app/public.
# Stage 2 (runtime): copies the static output into a lightweight Nginx
#                     image that serves the documentation on port 80.
# ==========================================================================

# ---------------------------------------------------------------------------
# Stage 1 - Build the static site
# ---------------------------------------------------------------------------
FROM python:3.13-slim AS builder

WORKDIR /app

# Install Python dependencies first (layer caching)
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

# Copy source files needed for the build
COPY build.py config.py template.html ./
COPY docs/ docs/
COPY static/ static/

# Generate the site
RUN python build.py

# ---------------------------------------------------------------------------
# Stage 2 - Serve with Nginx
# ---------------------------------------------------------------------------
FROM nginx:stable-alpine AS runtime

# Remove default Nginx static content
RUN rm -rf /usr/share/nginx/html/*

# Copy generated site from the builder stage
COPY --from=builder /app/public/ /usr/share/nginx/html/

# Custom Nginx config: SPA-friendly fallback, correct MIME types
COPY nginx.conf /etc/nginx/conf.d/default.conf

EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]
