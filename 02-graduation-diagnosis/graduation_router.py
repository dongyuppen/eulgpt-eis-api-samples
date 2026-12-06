# 발췌: routers/graduation.py 중 제가 추가한 엔드포인트 (PR #3, 아직 머지되지 않음)
from fastapi import APIRouter, Depends, HTTPException

from deps import get_session
from eis import EisSession
from eis.services import graduation as grad_svc

router = APIRouter(prefix="/graduation", tags=["졸업요건"])


# 신규 추가 졸업 진단_api
@router.get("/diagnosis", summary="졸업진단 종합 조회")
async def graduation_diagnosis(sess: EisSession = Depends(get_session)):
    """
    최저/이수학점, 핵심교양, 논문/시험, 졸업인증제 정보를 한 번에 반환합니다.
    """
    result = await grad_svc.get_graduation_diagnosis(sess)

    if result["error_code"] != 0:
        raise HTTPException(status_code=400, detail=result["error_msg"])

    # "datasets"에서 "graduation_status"로 변경
    return result["graduation_status"]
