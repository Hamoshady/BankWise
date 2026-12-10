import time
import pytest
from bankwise.integration.enrollment import identity_fields,missing_identity
from id_ocr.engine import OcrEngine,EngineError

def test_incomplete_ocr_is_not_repaired_with_guesses():
    result={'fields':{'first_name':'Test','national_id':'29901010101010'},'derived':{'birth_date_from_national_id':'1999-01-01'}}
    assert identity_fields(result)['birth_date']=='1999-01-01'
    assert {'address','occupation','expiry_date'}<=set(missing_identity(result))

def test_ocr_deadline_stops_further_inference_and_can_reset():
    engine=OcrEngine();engine._deadline.until=time.monotonic()-1
    calls=[]
    with pytest.raises(EngineError) as error: engine._timed(lambda:calls.append(True))
    assert error.value.code=='ocr_timeout' and not calls
    engine._deadline.until=float('inf');engine._timed(lambda:calls.append(True))
    assert calls==[True]
