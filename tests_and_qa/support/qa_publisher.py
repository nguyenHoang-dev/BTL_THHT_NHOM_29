"""QA-only publisher, appended to a temporary copy of SV2 publisher, not original."""
def publish_course_registered_event(canonical_event):
    import json, os, pika
    from dotenv import load_dotenv
    load_dotenv()
    exchange = os.getenv('RABBITMQ_EXCHANGE', 'academic.events')
    queue = os.getenv('RABBITMQ_QUEUE', 'finance.tuition.queue')
    routing = os.getenv('RABBITMQ_ROUTING_KEY', 'course.registered')
    conn = pika.BlockingConnection(pika.ConnectionParameters(
        host=os.getenv('RABBITMQ_HOST','127.0.0.1'), port=int(os.getenv('RABBITMQ_PORT','5672')),
        credentials=pika.PlainCredentials(os.getenv('RABBITMQ_USER','guest'),os.getenv('RABBITMQ_PASS','guest')),
        heartbeat=60, socket_timeout=5, blocked_connection_timeout=10))
    try:
        ch = conn.channel()
        ch.exchange_declare(exchange=exchange, exchange_type='direct', durable=True)
        ch.queue_declare(queue=queue, durable=True)
        ch.queue_bind(exchange=exchange, queue=queue, routing_key=routing)
        ch.confirm_delivery()
        ch.basic_publish(exchange=exchange, routing_key=routing, mandatory=True,
            body=json.dumps(canonical_event, ensure_ascii=False).encode(),
            properties=pika.BasicProperties(content_type='application/json', delivery_mode=2,
                message_id=canonical_event['event_id'], correlation_id=canonical_event['correlation_id']))
        return {'exchange':exchange,'queue':queue,'routing_key':routing,'delivery_mode':2,'confirmed':True}
    finally:
        conn.close()
