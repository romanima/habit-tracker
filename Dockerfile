version: "3.8"

services:
  db:
    container_name: postgres
    image: postgres:14.1-alpine
    restart: always
    env_file: .env
    ports:
      - "5432:5432"
    volumes:
      - db:/var/lib/postgresql/data
    networks: [backend]

  fastapi:
    container_name: fastapi
    build: .
    command: uvicorn api.main:app --reload --host 0.0.0.0 --port 8000
    env_file: .env
    ports: ["8000:8000"]
    depends_on: [db]
    volumes: [.:/code]
    networks: [backend]

  bot:
    container_name: bot
    build: .
    command: python -m bot.main
    env_file: .env
    depends_on: [fastapi]
    volumes: [.:/code]
    networks: [backend]

  cron_run:
    container_name: cron_run
    build: ./crontab
    command: cron -n
    depends_on: [bot]
    networks: [backend]

networks:
  backend:
    driver: bridge

volumes:
  db:
    driver: local
