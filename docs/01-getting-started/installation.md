# Установка S4Core

S4Core поддерживает несколько способов установки.

## Вариант 1: Docker (Рекомендуется)

Используйте официальный образ из Docker Hub:

```bash
docker run -p 9000:9000 \
  -e S4_ACCESS_KEY=admin \
  -e S4_SECRET_KEY=password \
  s4core/server
```

## Вариант 2: Сборка из исходников (Rust)

Вам потребуется Rust версии 1.75 или выше.

```bash
git clone [https://github.com/your-repo/s4core.git](https://github.com/your-repo/s4core.git)
cd s4core
cargo build --release
./target/release/s4core server
```

После запуска сервер будет доступен по адресу `http://127.0.0.1:9000`.
