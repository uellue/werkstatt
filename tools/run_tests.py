#!/usr/bin/env python3
"""Runs the tests in tests/ as `python3 -m unittest discover -s tests` does, spread over one worker
process per processor, and prints the failures and a summary in unittest's form.

Usage: python3 tools/run_tests.py [-j N] [-t SECONDS] [--start DIR] [--leave-out MODULE ...] [--done-fd N]

The tests are found by unittest's discovery; the workers are forks of this process, each takes the
next test when it is done with one. Each test runs alone with its class and module fixtures, so a
failing setUpClass is reported once per test of its class. --leave-out skips the test modules named
(e.g. test_werkstatt), for check.sh --fast.

Exits 0 when every test that ran passed (skips allowed); 1 when a test failed or erred, a module did
not import, a test passed that was expected to fail, no test ran, a worker process died, or the
deadline (-t) passed; 2 on wrong arguments. A dead worker and the deadline print the failures so far
and name the tests that had not finished. Code that catches the deadline's exception does not keep
the run going: 5 s later the runner kills its workers and ends.
With --done-fd N, it writes "passed" to file descriptor N as its last act after a run that passed:
a test module that ends the process while it is imported ends it with the status it chooses, and
the caller (check.sh) tells that from a pass by the missing word. Standard library only:
pytest-xdist does the same and is not used, so that the check needs no third-party package.
"""

import argparse
import concurrent.futures
import multiprocessing
import os
import signal
import sys
import time
import unittest

TESTS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tests")


def flatten(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from flatten(item)
        else:
            yield item


_tests = []


def start_worker(done_fd):
    """In each worker: the end marker is the parent's to write, and the parent's deadline is not the worker's."""
    if done_fd is not None:
        os.close(done_fd)
    signal.signal(signal.SIGALRM, signal.SIG_DFL)


def run_one(index):
    """Runs test number index; returns what the parent needs to report it."""
    result = unittest.TestResult()
    worker = os.getpid()
    try:
        unittest.TestSuite([_tests[index]]).run(result)
    finally:
        if os.getpid() != worker:  # a test forked and its child came back here: it must not act as a worker
            os._exit(1)
    problems = [
        (kind, test.id(), text)
        for kind, items in (("ERROR", result.errors), ("FAIL", result.failures))
        for test, text in items
    ]
    problems += [("UNEXPECTED SUCCESS", test.id(), "") for test in result.unexpectedSuccesses]
    return result.testsRun, len(result.skipped), problems


class Deadline(Exception):
    pass


def processors():
    try:
        return len(os.sched_getaffinity(0))  # the processors this process may use, e.g. in a container
    except AttributeError:
        return os.cpu_count() or 1


def finished(future):
    return future.done() and not future.cancelled() and future.exception() is None


def unfinished(futures):
    """The ids of the tests whose futures hold no result."""
    return sorted(test_id for future, test_id in futures.items() if not finished(future))


def report(problems):
    for kind, test_id, text in sorted(problems, key=lambda p: p[1]):
        print("=" * 70, file=sys.stderr)
        print(f"{kind}: {test_id}", file=sys.stderr)
        print("-" * 70, file=sys.stderr)
        print(text, file=sys.stderr)


def stop(pool, futures, why):
    """Reports the failures of the tests that finished and names those that did not; ends the workers."""
    signal.alarm(0)
    report([problem for future in futures if finished(future) for problem in future.result()[2]])
    test_ids = unfinished(futures)
    if test_ids:
        print(f"run_tests.py: {why}; these tests had not finished:", file=sys.stderr)
    else:
        print(
            f"run_tests.py: {why}; every test had finished, but a worker process did not end", file=sys.stderr
        )
    for test_id in test_ids:
        print(f"  {test_id}", file=sys.stderr)
    print(f"\nFAILED ({why})", file=sys.stderr)
    for worker in multiprocessing.active_children():  # the pool's workers are this process's only children
        worker.kill()
    pool.shutdown(wait=False, cancel_futures=True)
    return 1


def main(args):
    start = time.perf_counter()
    loader = unittest.TestLoader()
    suite = loader.discover(args.start, top_level_dir=args.start)
    if loader.errors:  # a module that does not import, or whose load_tests fails
        for text in loader.errors:
            print(text, file=sys.stderr)
        return 1
    found = list(flatten(suite))
    modules = {test.id().split(".")[0] for test in found}
    unknown = sorted(set(args.leave_out) - modules)
    if unknown:  # after a rename, the module would run in the fast check without anyone noticing
        print(f"run_tests.py: no test module {', '.join(unknown)} in {args.start}", file=sys.stderr)
        return 1
    _tests.extend(t for t in found if t.id().split(".")[0] not in args.leave_out)
    ran = skipped = 0
    problems = []
    # fork: the workers inherit the discovered tests (the tests are written for Linux, as the check is).
    # A worker that dies breaks the pool (BrokenProcessPool), where a multiprocessing.Pool would wait.
    # From the last test to the first: discovery goes by name, and the longest tests (test_werkstatt)
    # come last; started first, none of them is the one the others wait for at the end.
    pool = concurrent.futures.ProcessPoolExecutor(
        args.j,
        mp_context=multiprocessing.get_context("fork"),
        initializer=start_worker,
        initargs=(args.done_fd,),
    )
    futures = {}
    try:
        for i in reversed(range(len(_tests))):
            futures[pool.submit(run_one, i)] = _tests[i].id()
        for future in concurrent.futures.as_completed(futures):
            n, s, p = future.result()
            ran, skipped = ran + n, skipped + s
            problems += p
        pool.shutdown()  # under the deadline too: a worker can hang after its last test
        signal.alarm(0)
    except concurrent.futures.process.BrokenProcessPool:
        return stop(pool, futures, "a worker process died")
    except Deadline:
        return stop(pool, futures, f"the deadline of {args.t} s passed")
    report(problems)
    print("-" * 70, file=sys.stderr)
    left_out = f", left out: {' '.join(args.leave_out)}" if args.leave_out else ""
    print(
        f"Ran {ran} tests in {time.perf_counter() - start:.3f}s with {args.j} workers{left_out}",
        file=sys.stderr,
    )
    print(file=sys.stderr)
    if problems:
        print(f"FAILED ({len(problems)} problems, skipped={skipped})", file=sys.stderr)
        return 1
    if ran == 0:  # unittest discover exits with 5 here since Python 3.12
        print("FAILED (no tests found)", file=sys.stderr)
        return 1
    print(f"OK (skipped={skipped})" if skipped else "OK", file=sys.stderr)
    return 0


def positive_int(text):
    value = int(text)
    if value <= 0:
        raise argparse.ArgumentTypeError(f"must be greater than 0: {text}")
    return value


def open_fd(text):
    fd = int(text)
    try:
        os.fstat(fd)
    except OSError:
        raise argparse.ArgumentTypeError(f"file descriptor {fd} is not open") from None
    return fd


def folder(text):
    if not os.path.isdir(text):
        raise argparse.ArgumentTypeError(f"no folder {text}")
    return os.path.abspath(text)


def parse(argv):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument(
        "-j",
        type=positive_int,
        default=processors(),
        help="worker processes (default: one per processor this process may use)",
    )
    parser.add_argument(
        "-t",
        type=positive_int,
        default=600,
        metavar="SECONDS",
        help="deadline for the whole run, finding the tests included (default: 600)",
    )
    parser.add_argument(
        "--start",
        type=folder,
        default=TESTS,
        metavar="DIR",
        help="the folder in which to find the tests (default: tests/ of this repository)",
    )
    parser.add_argument(
        "--leave-out", nargs="+", default=[], metavar="MODULE", help="test modules not to run"
    )
    parser.add_argument(
        "--done-fd",
        type=open_fd,
        metavar="N",
        help='write "passed" to this open file descriptor after a run that passed',
    )
    return parser.parse_args(argv)


if __name__ == "__main__":
    arguments = parse(sys.argv[1:])
    if arguments.done_fd is not None:
        os.set_inheritable(arguments.done_fd, False)  # a program that a test starts does not get it

    alarms = []

    def on_alarm(signum, frame):
        alarms.append(signum)
        if len(alarms) == 1:
            # Said here, since unittest's discovery reports the exception as a module that does not import.
            # Discovery and code with `except Exception` can catch it: a second alarm ends the process.
            print(f"run_tests.py: the deadline of {arguments.t} s passed", file=sys.stderr)
            signal.alarm(5)
            raise Deadline
        print(
            f"run_tests.py: the deadline of {arguments.t} s passed, and 5 s later the run was still in "
            f"{frame.f_code.co_filename}:{frame.f_lineno}\n\nFAILED",
            file=sys.stderr,
        )
        sys.stderr.flush()
        for worker in multiprocessing.active_children():
            worker.kill()
        os._exit(1)

    signal.signal(signal.SIGALRM, on_alarm)
    signal.alarm(arguments.t)
    try:
        status = main(arguments)
    except Deadline:  # outside the run of the tests, which main handles
        print("\nFAILED", file=sys.stderr)
        status = 1
    signal.alarm(0)
    if status == 0 and arguments.done_fd is not None:
        os.write(arguments.done_fd, b"passed\n")
    sys.exit(status)
