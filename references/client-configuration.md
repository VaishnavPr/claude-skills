# Kafka Client Configuration

**Related Spec**: BASE-PLATFORM-DATA-SERVICES-SPEC.md (Section 4)

---

## 1. Connection Patterns

### 1.1 Bootstrap Servers

| Environment | Bootstrap Server |
|-------------|------------------|
| Internal | `kafka-kafka-bootstrap.kafka.svc.cluster.local:9092` |
| TLS | `kafka-kafka-bootstrap.kafka.svc.cluster.local:9093` |
| External (if enabled) | Via ingress/load balancer |

### 1.2 Authentication Methods

```yaml
# SASL/SCRAM (Recommended)
security.protocol: SASL_SSL
sasl.mechanism: SCRAM-SHA-512

# mTLS (Certificate-based)
security.protocol: SSL
ssl.keystore.location: /path/to/keystore.jks
```

---

## 2. Python Client (confluent-kafka)

### 2.1 Producer Configuration

```python
from confluent_kafka import Producer
import os

producer_config = {
    # Connection
    'bootstrap.servers': 'kafka-kafka-bootstrap.kafka.svc.cluster.local:9092',

    # Security
    'security.protocol': 'SASL_SSL',
    'sasl.mechanism': 'SCRAM-SHA-512',
    'sasl.username': os.getenv('KAFKA_USER'),
    'sasl.password': os.getenv('KAFKA_PASSWORD'),
    'ssl.ca.location': '/etc/kafka/certs/ca.crt',

    # Performance
    'acks': 'all',                    # Wait for all replicas
    'retries': 3,                     # Retry on failure
    'retry.backoff.ms': 100,
    'linger.ms': 5,                   # Batch messages
    'batch.size': 16384,              # 16KB batches
    'compression.type': 'lz4',

    # Reliability
    'enable.idempotence': True,       # Exactly-once semantics
    'max.in.flight.requests.per.connection': 5,
}

producer = Producer(producer_config)

def delivery_callback(err, msg):
    if err:
        print(f'Delivery failed: {err}')
    else:
        print(f'Delivered to {msg.topic()} [{msg.partition()}]')

# Usage
producer.produce(
    topic='events.created.v1',
    key='entity-123',
    value='{"event": "data"}',
    callback=delivery_callback
)
producer.flush()
```

### 2.2 Consumer Configuration

```python
from confluent_kafka import Consumer, KafkaError
import os

consumer_config = {
    # Connection
    'bootstrap.servers': 'kafka-kafka-bootstrap.kafka.svc.cluster.local:9092',

    # Security
    'security.protocol': 'SASL_SSL',
    'sasl.mechanism': 'SCRAM-SHA-512',
    'sasl.username': os.getenv('KAFKA_USER'),
    'sasl.password': os.getenv('KAFKA_PASSWORD'),
    'ssl.ca.location': '/etc/kafka/certs/ca.crt',

    # Consumer Group
    'group.id': 'my-service-consumers',
    'auto.offset.reset': 'earliest',

    # Processing
    'enable.auto.commit': False,      # Manual commit
    'max.poll.interval.ms': 300000,   # 5 minutes max processing
    'session.timeout.ms': 45000,
    'heartbeat.interval.ms': 15000,

    # Performance
    'fetch.min.bytes': 1,
    'fetch.max.wait.ms': 500,
    'max.partition.fetch.bytes': 1048576,  # 1MB
}

consumer = Consumer(consumer_config)
consumer.subscribe(['events.created.v1'])

# Usage
try:
    while True:
        msg = consumer.poll(timeout=1.0)
        if msg is None:
            continue
        if msg.error():
            if msg.error().code() == KafkaError._PARTITION_EOF:
                continue
            raise Exception(msg.error())

        # Process message
        process_message(msg.value())

        # Manual commit after successful processing
        consumer.commit(asynchronous=False)
finally:
    consumer.close()
```

### 2.3 Async Consumer Pattern

```python
from confluent_kafka import Consumer
import asyncio

class AsyncKafkaConsumer:
    def __init__(self, config: dict, topics: list):
        self.consumer = Consumer(config)
        self.consumer.subscribe(topics)
        self.running = True

    async def consume(self, handler):
        loop = asyncio.get_event_loop()
        while self.running:
            msg = await loop.run_in_executor(
                None,
                lambda: self.consumer.poll(timeout=1.0)
            )
            if msg and not msg.error():
                await handler(msg)
                self.consumer.commit(asynchronous=True)

    def stop(self):
        self.running = False
        self.consumer.close()

# Usage
async def handle_message(msg):
    data = json.loads(msg.value())
    await process_async(data)

consumer = AsyncKafkaConsumer(consumer_config, ['events.v1'])
await consumer.consume(handle_message)
```

---

## 3. Java Client

### 3.1 Producer Configuration

```java
Properties props = new Properties();
props.put("bootstrap.servers", "kafka-kafka-bootstrap.kafka.svc.cluster.local:9092");
props.put("security.protocol", "SASL_SSL");
props.put("sasl.mechanism", "SCRAM-SHA-512");
props.put("sasl.jaas.config",
    "org.apache.kafka.common.security.scram.ScramLoginModule required " +
    "username=\"" + System.getenv("KAFKA_USER") + "\" " +
    "password=\"" + System.getenv("KAFKA_PASSWORD") + "\";");

props.put("acks", "all");
props.put("retries", 3);
props.put("linger.ms", 5);
props.put("enable.idempotence", true);
props.put("key.serializer", "org.apache.kafka.common.serialization.StringSerializer");
props.put("value.serializer", "org.apache.kafka.common.serialization.StringSerializer");

KafkaProducer<String, String> producer = new KafkaProducer<>(props);
```

### 3.2 Consumer Configuration

```java
Properties props = new Properties();
props.put("bootstrap.servers", "kafka-kafka-bootstrap.kafka.svc.cluster.local:9092");
props.put("group.id", "my-service-consumers");
props.put("security.protocol", "SASL_SSL");
props.put("sasl.mechanism", "SCRAM-SHA-512");
props.put("sasl.jaas.config",
    "org.apache.kafka.common.security.scram.ScramLoginModule required " +
    "username=\"" + System.getenv("KAFKA_USER") + "\" " +
    "password=\"" + System.getenv("KAFKA_PASSWORD") + "\";");

props.put("enable.auto.commit", false);
props.put("auto.offset.reset", "earliest");
props.put("key.deserializer", "org.apache.kafka.common.serialization.StringDeserializer");
props.put("value.deserializer", "org.apache.kafka.common.serialization.StringDeserializer");

KafkaConsumer<String, String> consumer = new KafkaConsumer<>(props);
```

---

## 4. Connection Pooling

### 4.1 Producer Singleton Pattern

```python
from threading import Lock
from confluent_kafka import Producer

class KafkaProducerPool:
    _instance = None
    _lock = Lock()

    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._init_producer()
        return cls._instance

    def _init_producer(self):
        self.producer = Producer(producer_config)

    def send(self, topic: str, key: str, value: str, callback=None):
        self.producer.produce(topic, key=key, value=value, callback=callback)
        self.producer.poll(0)  # Trigger callbacks

    def flush(self, timeout: float = 10.0):
        self.producer.flush(timeout)

# Usage
producer = KafkaProducerPool()
producer.send('topic', 'key', 'value')
```

### 4.2 Consumer Group Management

```python
class ConsumerManager:
    def __init__(self, config: dict, topics: list, num_consumers: int = 1):
        self.consumers = []
        for _ in range(num_consumers):
            consumer = Consumer(config)
            consumer.subscribe(topics)
            self.consumers.append(consumer)

    def get_consumer(self) -> Consumer:
        # Round-robin or load-based selection
        return self.consumers[0]

    def close_all(self):
        for consumer in self.consumers:
            consumer.close()
```

---

## 5. Error Handling

### 5.1 Retry Logic

```python
from tenacity import retry, stop_after_attempt, wait_exponential

@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=10)
)
def produce_with_retry(producer, topic, key, value):
    producer.produce(topic, key=key, value=value)
    producer.flush(timeout=10)

# Dead Letter Queue pattern
def process_with_dlq(consumer, producer, dlq_topic):
    msg = consumer.poll(1.0)
    if msg is None:
        return

    try:
        process_message(msg)
        consumer.commit()
    except Exception as e:
        # Send to DLQ
        producer.produce(
            dlq_topic,
            key=msg.key(),
            value=msg.value(),
            headers=[('error', str(e).encode())]
        )
        consumer.commit()
```

### 5.2 Health Check

```python
from confluent_kafka.admin import AdminClient

def kafka_health_check() -> bool:
    try:
        admin = AdminClient({'bootstrap.servers': BOOTSTRAP_SERVERS})
        cluster_metadata = admin.list_topics(timeout=5)
        return len(cluster_metadata.topics) > 0
    except Exception:
        return False
```

---

## 6. Environment Variables

### 6.1 Required Variables

```yaml
env:
  - name: KAFKA_BOOTSTRAP_SERVERS
    value: "kafka-kafka-bootstrap.kafka.svc.cluster.local:9092"
  - name: KAFKA_USER
    valueFrom:
      secretKeyRef:
        name: kafka-user-credentials
        key: username
  - name: KAFKA_PASSWORD
    valueFrom:
      secretKeyRef:
        name: kafka-user-credentials
        key: password
```

### 6.2 Configuration Class

```python
from pydantic_settings import BaseSettings

class KafkaSettings(BaseSettings):
    bootstrap_servers: str = "kafka-kafka-bootstrap.kafka.svc.cluster.local:9092"
    user: str
    password: str
    group_id: str = "default-group"
    security_protocol: str = "SASL_SSL"
    sasl_mechanism: str = "SCRAM-SHA-512"

    class Config:
        env_prefix = "KAFKA_"
```

---

## 7. References

- [Confluent Python Client](https://docs.confluent.io/platform/current/clients/confluent-kafka-python/)
- [librdkafka Configuration](https://github.com/confluentinc/librdkafka/blob/master/CONFIGURATION.md)
- Base Platform: `etp-argocd-apps/kafka-operator/`
