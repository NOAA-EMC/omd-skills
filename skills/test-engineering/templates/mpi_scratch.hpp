#ifndef OMD_TEST_ENGINEERING_MPI_SCRATCH_HPP
#define OMD_TEST_ENGINEERING_MPI_SCRATCH_HPP

#include <chrono>
#include <filesystem>
#include <stdexcept>
#include <string>
#include <system_error>

#include <mpi.h>
#include <unistd.h>

namespace mpi_gtest {

// Each rank owns its directory. No shared filesystem or collective cleanup is
// required, so a failed assertion cannot strand peers in the destructor.
class ScopedMpiScratchDir {
 public:
  explicit ScopedMpiScratchDir(MPI_Comm comm = MPI_COMM_WORLD) {
    int rank = 0;
    MPI_Comm_rank(comm, &rank);
    const auto base = std::filesystem::temp_directory_path();
    const auto stamp = std::chrono::steady_clock::now().time_since_epoch().count();
    const auto prefix = "omd-mpi-" + std::to_string(::getpid()) + "-" +
                        std::to_string(rank) + "-" + std::to_string(stamp);
    for (int retry = 0; retry < 32; ++retry) {
      auto candidate = base / (prefix + "-" + std::to_string(retry));
      if (std::filesystem::create_directory(candidate)) {
        path_ = candidate;
        return;
      }
    }
    throw std::runtime_error("could not create a unique MPI test directory");
  }

  ScopedMpiScratchDir(const ScopedMpiScratchDir&) = delete;
  ScopedMpiScratchDir& operator=(const ScopedMpiScratchDir&) = delete;

  ~ScopedMpiScratchDir() {
    std::error_code ignored;
    std::filesystem::remove_all(path_, ignored);
  }

  const std::filesystem::path& path() const noexcept { return path_; }

 private:
  std::filesystem::path path_;
};

}  // namespace mpi_gtest

#endif
