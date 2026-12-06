# 발췌: routers/grade.py 중 제가 추가한 엔드포인트 (PR #1, 머지됨)
from fastapi import APIRouter, Depends, HTTPException, Query

from deps import get_session
from eis import EisSession
from eis.services import grade as grade_svc

router = APIRouter(prefix="/grade", tags=["성적"])


#신규 추가_학기 별 성적 상세 조회
@router.get("/details", summary="학기별 상세 성적 조회 (과목별)")
async def semester_grade_details(
    year: str = Query(..., description="연도"),
    smr_type: str = Query(..., description="학기 구분"),
    smr: str = Query(..., description="학기"),
    sess: EisSession = Depends(get_session)
):
    result = await grade_svc.get_semester_grade_details(sess, year, smr_type, smr)
    if result["error_code"] != 0:
        raise HTTPException(status_code=400, detail=result["error_msg"])
    return result["datasets"]
