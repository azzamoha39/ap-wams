FROM node:18-alpine

WORKDIR /app

COPY package*.json .
RUN npm install

COPY . .

# Expose the Vite dev server on all interfaces so Docker can reach it
CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0"]
