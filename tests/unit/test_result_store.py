#uv run pytest
from storage.result_store import RequestStatus, RequestResult, RequestRecord, RequestStore
import threading

def test_create_request_record():
    new_record = RequestRecord(status=RequestStatus.QUEUED)

    assert new_record.status == RequestStatus.QUEUED
    assert new_record.result == None
    assert new_record.error == None

def test_put_get_request_record():
    request_id = 'mock_request_id'
    new_record = RequestRecord(status=RequestStatus.QUEUED)
    result_store =  RequestStore()
    result_store.put(request_id, new_record)

    record = result_store.get(request_id)
    assert record.status == RequestStatus.QUEUED
    assert record.result is None
    assert record.error is None

def test_update_status_request_record():
    request_id = 'mock_request_id'
    new_record = RequestRecord(status=RequestStatus.QUEUED)
    result_store =  RequestStore()
    result_store.put(request_id, new_record)
    result_store.update_status(request_id, RequestStatus.RUNNING)

    record = result_store.get(request_id)
    assert record.status == RequestStatus.RUNNING

def test_mark_success_request_result():
    request_id = 'mock_request_id'
    new_record = RequestRecord(status=RequestStatus.QUEUED)
    result_store =  RequestStore()
    result_store.put(request_id, new_record)
    request_result = RequestResult(output='test', tokens_generated=8, model_name='toy')
    result_store.mark_success(request_id, request_result)

    record = result_store.get(request_id)
    assert record.status == RequestStatus.SUCCESS
    assert record.error is None
    assert record.result == request_result

def test_mark_failed_request_result():
    request_id = 'mock_request_id'
    new_record = RequestRecord(status=RequestStatus.QUEUED)
    result_store =  RequestStore()
    result_store.put(request_id, new_record)
    result_store.mark_failed(request_id, 'test_error')

    record = result_store.get(request_id)
    assert record.status == RequestStatus.FAILED
    assert record.error == 'test_error'
    assert record.result is None


def test_get_unknown_request_returns_none():
    request_id = 'mock_request_id_unknown'
    result_store =  RequestStore()

    record = result_store.get(request_id)
    assert record is None

def test_concurrent_put():
    def create_records(i: int, result_store:RequestStore): 
        request_id = f'mock_request_id_{i}'
        new_record = RequestRecord(status=RequestStatus.QUEUED)
        result_store.put(request_id, new_record)


    threads = []
    result_store =  RequestStore()
    for i in range(10):
        t = threading.Thread(target=create_records, args=(i,result_store,))
        t.start()
        threads.append(t)
    for t in threads:
        t.join()

    for i in range(10):
        request_id = f'mock_request_id_{i}'
        record = result_store.get(request_id)
        assert record is not None
        assert record.status == RequestStatus.QUEUED
        assert record.error is None
        assert record.result is None












