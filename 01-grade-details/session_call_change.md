# `EisSession.call()` 변경 (같은 PR)

기존에는 요청 XML을 만들 때 데이터셋 액션 값을 문자열 상수로 고정해 넘기고 있었습니다.
상세 성적 조회가 다른 액션 값을 요구해서, 이를 인자로 빼고 기본값을 학사 조회용 값으로 바꿨습니다.

```diff
         pgm_path: str = "unknown",
         menu_id: str = "unknown",
+        ds_action: str = "eishs",  # 새로 추가 (학사 데이터를 기본값으로)
     ) -> dict:
...
-            ds_action="eisoa",
+            ds_action=ds_action,
```

> 한계: **기본값 자체를 바꿨기 때문에** 인자를 넘기지 않는 기존 호출이 보내는 값도 달라집니다. 이 변경 뒤 기존 엔드포인트를 모두 다시 확인했다는 기록은 남아 있지 않습니다.
