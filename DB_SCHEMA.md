# DB 구조

DB 파일: `data/silverorder_training.db`

## profiles

사용자의 훈련 상태를 저장합니다. 현재는 로컬 단일 사용자 프로필입니다.

- xp
- level
- current_stage
- total_sessions
- success_sessions

## stage_sessions

스테이지 1회 도전 기록입니다.

- session_id
- stage_id
- mode
- order_type
- payment_method
- status
- score
- xp_awarded
- total
- elapsed_ms

## orders

완료된 주문의 전체 정보입니다.

- order_id
- session_id
- stage_id
- mode
- order_type
- payment_method
- total
- elapsed_ms

## order_items

주문에 들어간 메뉴 상세입니다.

- order_id
- menu_id
- name
- qty
- unit_total
- options_json

## session_events

사용자가 연습 중 한 행동을 저장합니다.

- start_session
- choose_order_type
- choose_category
- open_menu
- choose_option
- add_to_cart
- open_help
- complete_order

## step_timings

단계 이동에 걸린 시간을 저장합니다.

예시:

```text
category -> menu: 8200ms
menu -> option: 13100ms
cart -> payment: 9200ms
```

## mistakes

서버가 판정한 실수를 저장합니다.

예시 코드:

- wrong_order_type
- wrong_payment
- missing_or_low_qty
- wrong_qty
- extra_or_wrong_item
- slow_overall
- slow_step
