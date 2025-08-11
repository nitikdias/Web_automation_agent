import asyncio
from crawl4ai import *

async def main():
    async with AsyncWebCrawler() as crawler:
        result = await crawler.arun(
            url="https://practicetestautomation.com/practice-test-login/",
        )
        print(result.html)

if __name__ == "__main__":
    asyncio.run(main())