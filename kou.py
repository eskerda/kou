import sys
import json
import asyncio
import logging

import aiohttp


log = logging.getLogger("kou")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[logging.StreamHandler(stream=sys.stderr)],
    datefmt='%H:%M:%S',
)


def Request(url, * args, callback=None, errback=None, method="GET", ** kwargs):

    def default_callback(response, data):
        yield response, data

    def default_errback(response, exception):
        log.exception(exception)

    callback = callback or default_callback
    errback = errback or default_errback

    async def request(s, con_sem):
        async with con_sem:
            try:
                async with s.request(method, url, *args, **kwargs) as response:
                    log.info('%s %s -> %s', method, url, response.status)
                    data = await response.read()
            except Exception as e:
                return errback(None, e)

        return callback(response, data)

    return request


def kou(things, * processors, timeout=None, concurrent_requests=100):

    con_sem = asyncio.BoundedSemaphore(concurrent_requests)

    timeout = aiohttp.ClientTimeout(total=timeout)

    async def executor(things):

        if not things:
            return

        async with aiohttp.ClientSession(timeout=timeout) as session:

            tasks = []

            for thing in things:
                if callable(thing):
                    tasks.append(thing(session, con_sem))
                else:
                    yield thing

            for coro in asyncio.as_completed(tasks):
                async for x in executor(await coro):
                    yield x


    processors = processors or []

    async def wrap():
        r = []
        async for x in executor(things):
            for p in processors:
                if x is None:
                    break
                x = p(x)

            if x is None:
                continue

            r.append(x)

        return r

    loop = asyncio.get_event_loop()
    return list(filter(None, loop.run_until_complete(wrap())))
