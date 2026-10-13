import asyncio

import httpx

from backend.cdse_auth import get_access_token


async def main():
    try:
        token = await get_access_token()

        if token:
            print("SUCCESS: Copernicus authentication worked.")
            print("An access token was received. Its value is hidden.")

    except httpx.HTTPStatusError as error:
        print(
            "Authentication failed. "
            f"HTTP status: {error.response.status_code}"
        )
        print("Check your credentials and account settings.")

    except (httpx.HTTPError, RuntimeError) as error:
        print(f"Authentication could not be completed: {error}")


if __name__ == "__main__":
    asyncio.run(main())