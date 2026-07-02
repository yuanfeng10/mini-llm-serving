# create a new terminal: python3 client.py
import threading
import requests
import time
from config import CLIENT_POLL_REQUEST_TIME_OUT 

URL = 'http://127.0.0.1:8000/generate'

def wait_for_result(request_id: str)-> str:
    start = time.time()
    while True:
        if time.time() - start > CLIENT_POLL_REQUEST_TIME_OUT:
            raise TimeoutError(f"request {request_id} time out!")
        try:
            response = requests.get(
                f"http://127.0.0.1:8000/result/{request_id}",
                timeout=5,
            )
            try:
                response.raise_for_status() #raise server side exceptions like 500， 404
            except requests.exceptions.HTTPError as e:
                if response.status_code == 404:
                    raise RuntimeError(
                        f"request_id {request_id} was not found on the server"
                    ) from e
                
                if 500 <= response.status_code < 600:
                    print(f"server error, retrying: {e}")
                    time.sleep(0.2)
                    continue

                raise RuntimeError(
                    f"unexpected HTTP error: {response.status_code}, {response.text}"
                ) from e

        #handle the tempory network error, retry
        except requests.exceptions.RequestException as e:
            # Temporary network error: connection issue, timeout, DNS, etc.
            print(f"tempory request error:{e}")
            time.sleep(0.2)
            continue

        data = response.json()
        print(
            f"request={request_id} "
            f"status={data['status']}"
        )
        if data['status'] == 'success':
            return data['result']
        elif data['status'] == 'failed':
            raise RuntimeError(f"request {request_id} failed: {data['error']}") #raise request error that swallowed by the server side

        if data["status"] not in {"queued", "running"}:
            raise RuntimeError(
                f"unexpected request status: {data['status']}"
            )
            
        
        time.sleep(0.2)


def send_requests(i):
    response = requests.post(
        URL,
        json={
            "prompt": f"hello{i}",
            "max_new_tokens": 16,
            "temperature": 0.8,
        }
    )
    response.raise_for_status()
    data = response.json()
    request_id = data['request_id']
    status = data['status']
    print(
        f"request={request_id} "
        f"status={status}"
    )

    result = wait_for_result(request_id)
    print(
        f"request={request_id} "
        f"result={result}"
    )



threads = []
for i in range(10):
    t = threading.Thread(target=send_requests, args=(i,), daemon=True)
    t.start()
    threads.append(t)
for t in threads:
    t.join()

