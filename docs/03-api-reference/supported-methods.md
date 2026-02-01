# Поддерживаемые методы S3

Ниже приведена таблица совместимости с протоколом S3.

| Метод | Описание | Статус |
| :--- | :--- | :--- |
| `PutObject` | Загрузка объекта | ✅ Полная |
| `GetObject` | Скачивание объекта | ✅ Полная |
| `ListObjectsV2` | Список файлов | ✅ Полная |
| `DeleteObject` | Удаление файла | ✅ Полная |
| `CopyObject` | Копирование на сервере | ⚠️ Частичная |
| `PutBucketLifecycle` | Политики жизни | ❌ В планах |

## Пример использования (Python boto3)

```python
import boto3

s3 = boto3.client('s3',
    endpoint_url='http://localhost:9000',
    aws_access_key_id='admin',
    aws_secret_access_key='password'
)

s3.create_bucket(Bucket='my-bucket')
s3.upload_file('test.txt', 'my-bucket', 'hello.txt')
```
