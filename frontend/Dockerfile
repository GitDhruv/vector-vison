# Fast & lightweight production Nginx container for UI
FROM nginx:alpine

# Copy web assets
COPY public/ /usr/share/nginx/html

# Configure Nginx to listen on port 8080 (GCP Cloud Run standard)
ENV PORT=8080
RUN sed -i 's/listen  *80;/listen 8080;/g' /etc/nginx/conf.d/default.conf

EXPOSE 8080

CMD ["nginx", "-g", "daemon off;"]
