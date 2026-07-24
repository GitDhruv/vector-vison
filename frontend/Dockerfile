# Build stage: compile the React TypeScript app
FROM node:20-alpine AS builder
WORKDIR /app

COPY package*.json ./
RUN npm ci --legacy-peer-deps

COPY . .
RUN npm run build

# Runtime stage: serve the compiled app with Nginx
FROM nginx:alpine

COPY --from=builder /app/build /usr/share/nginx/html

# Configure Nginx to listen on port 80 for standard Docker and local localhost access
RUN sed -i 's/listen       80;/listen 80;/g' /etc/nginx/conf.d/default.conf \
 && sed -i 's/listen  \[::\]:80;/listen  [::]:80;/g' /etc/nginx/conf.d/default.conf

EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]
