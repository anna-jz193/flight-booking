import json
from concurrent.futures import ThreadPoolExecutor
from getpass import getpass
from threading import Barrier
from urllib.error import HTTPError
from urllib.request import Request, urlopen


BOOKING_URL = "http://127.0.0.1:8000/bookings"
FLIGHT_ID = 5


def book_once(request_id, token, barrier):
    body = json.dumps({
        "flight_instance_id": FLIGHT_ID,
    }).encode("utf-8")

    request = Request(
        BOOKING_URL,
        data=body,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {token}",
        },
        method="POST",
    )

    barrier.wait(timeout=10)

    try:
        with urlopen(request, timeout=15) as response:
            return (
                request_id,
                response.status,
                response.read().decode("utf-8"),
            )

    except HTTPError as error:
        with error:
            return (
                request_id,
                error.code,
                error.read().decode("utf-8"),
            )


def main():
    token = getpass("粘贴新的 access_token 后回车：").strip()
    barrier = Barrier(2)

    with ThreadPoolExecutor(max_workers=2) as executor:
        futures = [
            executor.submit(book_once, request_id, token, barrier)
            for request_id in (1, 2)
        ]

        results = [future.result() for future in futures]

    for request_id, status, body in results:
        print(f"\n请求 {request_id}：HTTP {status}")
        print(body)

    statuses = sorted(status for _, status, _ in results)
    print("\n状态码汇总：", statuses)


if __name__ == "__main__":
    main()