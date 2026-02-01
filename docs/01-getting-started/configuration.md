# Конфигурация

S4Core конфигурируется через файл `config.toml` или переменные окружения.

## Пример config.toml

```toml
[server]
address = "0.0.0.0"
port = 9000

[storage]
# Путь к директории для хранения данных
backend = "fs"
path = "/var/lib/s4core/data"

[security]
enable_tls = true
cert_file = "/etc/s4core/cert.pem"
key_file = "/etc/s4core/key.pem"
```

## Переменные окружения

Любой параметр из конфига можно переопределить через ENV, используя префикс `S4_`:

* `S4_SERVER_PORT=9090`
* `S4_STORAGE_PATH=/tmp/data`
