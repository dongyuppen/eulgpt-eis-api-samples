# 발췌: eis/services/graduation.py 중 제가 추가한 함수 (PR #3, feature/graduation_diagnosis, 아직 머지되지 않음)
# 학교 EIS 내부 식별자(쿼리 ID·화면 경로·컬럼명·엔드포인트)는 SQL / SCREEN / COL / EIS_ENDPOINT 상수로 바꿨고
# 상수 정의 파일(eis_ids.py)은 공개하지 않았습니다. 이 때문에 단독으로 실행되지 않습니다.
import datetime

from ..session import EisSession
from ..eis_ids import SQL, SCREEN, COL, EIS_ENDPOINT   # 비공개


# 신규 추가_졸업 진단 api
async def get_graduation_diagnosis(sess: EisSession) -> dict:
    uid = sess.session_info.get("USER_ID", "")
    org_cls_cd = sess.session_info.get("ORG_CLS_CD", "")
    pgm_path = SCREEN.DIAGNOSIS

    # 1. 교육과정연도 추출용
    res_m01 = await sess.call(
        svc_id="getM01", endpoint=EIS_ENDPOINT, sql_id=SQL.CURRICULUM_YEAR,
        action="getList", parameters={"SNO": uid, "ORG_CLS_CD": org_cls_cd},
        pgm_path=SCREEN.CURRICULUM_YEAR, ds_action="eishs"
    )
    if res_m01["error_code"] != 0: return res_m01

    main_out = res_m01["datasets"].get("output1", [])
    costud_yy = main_out[0].get(COL.CURRICULUM_YEAR, uid[:4]) if main_out else uid[:4]

    now = datetime.datetime.now()
    yy, smr = str(now.year), ("10" if now.month < 8 else "20")

    # 2. 전체 학점 요약
    res_summary = await sess.call(
        svc_id="getSummary", endpoint=EIS_ENDPOINT, sql_id=SQL.SUMMARY,
        action="getList", parameters={"ORG_CLS_CD": org_cls_cd, "YY": yy, "SMR": smr, "COSTUD_YY": costud_yy, "SNO": uid},
        pgm_path=pgm_path, ds_action="eishs"
    )

    # 3. 핵심교양 영역별 요약
    res_core = await sess.call(
        svc_id="getCoreGenEd", endpoint=EIS_ENDPOINT, sql_id=SQL.CORE_SUMMARY,
        action="getList", parameters={"COSTUD_YY": costud_yy, "SNO": uid},
        pgm_path=pgm_path, ds_action="eishs"
    )

    # 3-1. 핵심교양 과목 리스트 후보 3개를 조회 (어느 쪽이 실제 리스트인지는 아래에서 판독)
    params = {"SNO": uid, "ORG_CLS_CD": org_cls_cd, "COSTUD_YY": costud_yy, "YY": yy, "SMR": smr}
    res_s02 = await sess.call(svc_id="getL2", endpoint=EIS_ENDPOINT, sql_id=SQL.CORE_LIST_A, action="getList", parameters=params, pgm_path=pgm_path, ds_action="eishs")
    res_s03 = await sess.call(svc_id="getL3", endpoint=EIS_ENDPOINT, sql_id=SQL.CORE_LIST_B, action="getList", parameters=params, pgm_path=pgm_path, ds_action="eishs")
    res_s04 = await sess.call(svc_id="getL4", endpoint=EIS_ENDPOINT, sql_id=SQL.CORE_LIST_C, action="getList", parameters=params, pgm_path=pgm_path, ds_action="eishs")

    list_s02 = res_s02.get("datasets", {}).get("output1", [])
    list_s03 = res_s03.get("datasets", {}).get("output1", [])
    list_s04 = res_s04.get("datasets", {}).get("output1", [])

    core_list_data = []
    # 누가 진짜 '핵심교양 리스트'인지 자동 판독 (영역 코드 컬럼을 가졌는지 확인)
    for cand in [list_s02, list_s03, list_s04]:
        if cand and isinstance(cand, list) and len(cand) > 0:
            keys = [str(k).upper() for k in cand[0].keys()]
            if COL.CORE_AREA in keys:
                core_list_data = cand
                break

    # 4. 졸업인증제 분야별 요약
    res_cert_sum = await sess.call(
        svc_id="getCertSum", endpoint=EIS_ENDPOINT, sql_id=SQL.CERT_SUMMARY,
        action="getList", parameters={"ORG_CLS_CD": org_cls_cd, "COSTUD_YY": costud_yy, "SNO": uid},
        pgm_path=pgm_path, ds_action="eishs"
    )

    # 5. 졸업인증제 상세
    res_cert_detail = await sess.call(
        svc_id="getCertDetail", endpoint=EIS_ENDPOINT, sql_id=SQL.CERT_DETAIL,
        action="getList", parameters={"ORG_CLS_CD": org_cls_cd, "SNO": uid},
        pgm_path=pgm_path, ds_action="eishs"
    )

    # 데이터 안전 추출
    sum_data = res_summary.get("datasets", {}).get("output1", [{}])[0] if res_summary.get("datasets", {}).get("output1") else {}
    core_data = res_core.get("datasets", {}).get("output1", [{}])[0] if res_core.get("datasets", {}).get("output1") else {}
    cert_sum_data = res_cert_sum.get("datasets", {}).get("output1", [{}])[0] if res_cert_sum.get("datasets", {}).get("output1") else {}
    cert_list = res_cert_detail.get("datasets", {}).get("output1", [])

    # 자동 판독된 데이터를 기반으로 과목명 매핑
    core_subjects = {f"area_{i:02d}": [] for i in range(1, 7)}
    for item in core_list_data:
        area_code = str(item.get(COL.CORE_AREA, item.get(COL.CORE_AREA.lower(), ""))).strip()
        subject_name = str(item.get(COL.SUBJECT_NAME, item.get(COL.SUBJECT_NAME.lower(), "")))
        point = str(item.get(COL.POINT, item.get(COL.POINT.lower(), "0")))

        if area_code.isdigit():
            idx = int(area_code)
            area_key = f"area_{idx:02d}"
            if area_key in core_subjects:
                core_subjects[area_key].append({
                    "name": subject_name,
                    "credits": point
                })

    return {
        "error_code": 0,
        "error_msg": "",
        "graduation_status": {
            "summary": {
                "total_required": str(sum_data.get(COL.TOTAL_REQUIRED, "0")),
                "total_acquired": str(sum_data.get(COL.TOTAL_ACQUIRED, "0")),
                "major_acquired": str(sum_data.get(COL.MAJOR_ACQUIRED, "0")),
                "ge_acquired": str(sum_data.get(COL.GE_ACQUIRED, "0")),
                "thesis_pass": sum_data.get(COL.THESIS_PASS) == "1",
                "exam_pass": sum_data.get(COL.EXAM_PASS) == "1",
            },
            "core_gen_ed": {
                f"area_{i:02d}": {
                    "subject_count": str(core_data.get(COL.core_count(i), "0")),
                    "credits": str(core_data.get(COL.core_credits(i), "0")),
                    "subjects": core_subjects[f"area_{i:02d}"]
                } for i in range(1, 7)
            },
            "cert_summary": {
                f"field_{i}": {
                    "is_passed": cert_sum_data.get(COL.cert_passed(i), "N") == "Y",
                    "pass_count": str(cert_sum_data.get(COL.cert_count(i), "0"))
                } for i in range(1, 6)
            },
            "cert_details": [
                {
                    "category": item.get(COL.CERT_CATEGORY, ""),
                    "name": item.get(COL.CERT_NAME, ""),
                    "is_admitted": item.get(COL.CERT_ADMITTED) == "1"
                } for item in cert_list
            ],
        }
    }
