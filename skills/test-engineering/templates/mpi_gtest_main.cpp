#include <cstdio>

#include <gtest/gtest.h>
#include <mpi.h>

namespace mpi_gtest {

// Listener installed on non-root ranks (rank != 0): stays completely silent
// when assertions pass, but prints rank-tagged Suite.Test diagnostics on failure.
class NonRootFailureListener : public ::testing::EmptyTestEventListener {
 public:
  explicit NonRootFailureListener(int rank) : rank_(rank) {}

  void OnTestPartResult(const ::testing::TestPartResult& result) override {
    if (result.failed()) {
      const auto* info =
          ::testing::UnitTest::GetInstance()->current_test_info();
      std::fprintf(
          stderr,
          "\n[MPI Rank %d FAILURE] %s.%s (%s:%d)\n%s\n",
          rank_,
          info ? info->test_suite_name() : "<unknown_suite>",
          info ? info->name() : "<unknown_test>",
          result.file_name() ? result.file_name() : "<unknown>",
          result.line_number(),
          result.message());
      std::fflush(stderr);
    }
  }

 private:
  int rank_;
};

}  // namespace mpi_gtest

int main(int argc, char** argv) {
  int provided = 0;
  if (MPI_Init_thread(&argc, &argv, MPI_THREAD_FUNNELED, &provided) != MPI_SUCCESS) {
    return 1;
  }
  if (provided < MPI_THREAD_FUNNELED) {
    std::fputs("MPI_THREAD_FUNNELED is unavailable\n", stderr);
    MPI_Finalize();
    return 1;
  }
  ::testing::InitGoogleTest(&argc, argv);

  int rank = 0;
  MPI_Comm_rank(MPI_COMM_WORLD, &rank);

  ::testing::TestEventListeners& listeners =
      ::testing::UnitTest::GetInstance()->listeners();

  if (rank != 0) {
    delete listeners.Release(listeners.default_result_printer());
    listeners.Append(new mpi_gtest::NonRootFailureListener(rank));
  }

  // Collective tests must execute matching MPI calls across ranks. A final
  // status reduction cannot recover from a mismatched collective in a test.
  const int local_status = RUN_ALL_TESTS();
  int global_status = 0;
  MPI_Allreduce(
      &local_status, &global_status, 1, MPI_INT, MPI_MAX, MPI_COMM_WORLD);

  if (local_status != 0 && rank != 0) {
    std::fprintf(
        stderr,
        "[MPI GTest] Rank %d exited with failure status %d.\n",
        rank,
        local_status);
    std::fflush(stderr);
  }

  MPI_Finalize();
  return global_status;
}
