# 발췌: eis/services/grade.py 중 제가 추가한 함수 (PR #1, 머지됨)
# 학교 EIS 내부 식별자(쿼리 ID·화면 경로·메뉴 ID·엔드포인트)는 SQL / SCREEN / EIS_ENDPOINT 상수로 바꿨고
# 상수 정의 파일(eis_ids.py)은 공개하지 않았습니다.
from ..session import EisSession
from ..eis_ids import SQL, SCREEN, EIS_ENDPOINT   # 비공개


#신규 추가_학기 별 성적 상세 조회
async def get_semester_grade_details(sess: EisSession, yy: str, smr_type_cd: str, smr: str) -> dict:
    uid = sess.session_info.get("USER_ID", "")
    org_cls_cd = sess.session_info.get("ORG_CLS_CD", "")

    # 전달받은 연도, 학기구분, 학기를 합쳐서 상세 조회가 요구하는 포맷으로 만듦 (예: 20251020)
    yy_smr = f"{yy}{smr_type_cd}{smr}"

    params = {
        "SNO": uid,
        "ORG_CLS_CD": org_cls_cd,
        "ADMT_GRADE_YN": "1",
        "YY_SMR": yy_smr,
        "DPMJ_MAJR_CD": ""  # 빈 파라미터도 확실하게 전송
    }

    return await sess.call(
        svc_id="getSemesterGradeDetails",
        endpoint=EIS_ENDPOINT,
        sql_id=SQL.GRADE_DETAILS,
        action="getList",
        parameters=params,
        pgm_path=SCREEN.GRADE_DETAILS,
        menu_id=SCREEN.MENU_ID,
        ds_action="eishs"   # 학사 DB 조회 액션 지정
    )
