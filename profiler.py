import cProfile, pstats, io, datetime
import os


def do_cprofile(func):
    def profiled_func(*args, **kwargs):
        profile = cProfile.Profile()
        try:
            if not os.path.exists("profile_stats"):
                os.makedirs("profile_stats")
            datafn = func.__name__ + ".profile"
            datafn = "./profile_stats/" + datafn
            profile.enable()
            result = func(*args, **kwargs)
            profile.disable()
            return result
        finally:
            s = io.StringIO()
            sortby = "cumulative"
            ps = pstats.Stats(profile, stream=s).sort_stats(sortby)
            ps.print_stats()
            with open(datafn, "w") as perf_file:
                perf_file.write(f"{datetime.datetime.now()}\n")
                perf_file.write(s.getvalue())

    return profiled_func


def get_number():
    for x in range(5000000):
        yield x


@do_cprofile
def expensive_function():
    for x in get_number():
        i = x ^ x ^ x
    return "some result!"


# perform profiling
# for i in range(3):
if __name__ == "__main__":
    result = expensive_function()
