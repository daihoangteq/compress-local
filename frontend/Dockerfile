# Simple Dockerfile for Vite-based React frontend
FROM node:20-alpine
WORKDIR /app
COPY package.json package-lock.json* yarn.lock* ./
RUN npm install --frozen-lockfile || yarn install --frozen-lockfile
COPY . .
EXPOSE 51111
CMD ["npm", "run", "dev", "--", "--host", "--port", "51111"]
