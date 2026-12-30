#include "SleepFrameCache.h"

#include <Logging.h>

#include <algorithm>
#include <cstdio>
#include <cstring>
#include <string_view>

namespace SleepFrameCache {
namespace {

constexpr char FRAME_DIR[] = "/.crosspoint/sleep-frames";
constexpr char MAGIC[] = {'C', 'S', 'F', 'R'};
constexpr uint8_t VERSION = 1;
constexpr uint8_t MAX_PLANES = 3;
constexpr uint32_t SAMPLE_COUNT = 16;

#pragma pack(push, 1)
struct Header {
  char magic[4];
  uint8_t version;
  uint8_t planes;
  uint32_t planeBytes;
  uint32_t variant;
  uint64_t source;
};
#pragma pack(pop)

uint64_t fnv1a64(const void* data, const size_t length, uint64_t hash = 14695981039346656037ULL) {
  const auto* bytes = static_cast<const uint8_t*>(data);
  for (size_t i = 0; i < length; ++i) {
    hash ^= bytes[i];
    hash *= 1099511628211ULL;
  }
  return hash;
}

std::string framePath(const std::string_view imagePath) {
  char path[64];
  snprintf(path, sizeof(path), "%s/%016llx.bin", FRAME_DIR,
           static_cast<unsigned long long>(fnv1a64(imagePath.data(), imagePath.size())));
  return path;
}

}  // namespace

bool sourceIdentity(HalFile& file, uint64_t& identity) {
  const uint64_t size = file.fileSize64();
  const uint32_t modified = file.modificationTime();
  uint64_t hash = fnv1a64(&size, sizeof(size));
  hash = fnv1a64(&modified, sizeof(modified), hash);

  // The first sample covers the BMP header and palette, the last one the end of the file.
  uint8_t sample[256];
  const uint64_t lastOffset = size > sizeof(sample) ? size - sizeof(sample) : 0;
  for (uint32_t i = 0; i < SAMPLE_COUNT; ++i) {
    const uint64_t offset = lastOffset * i / (SAMPLE_COUNT - 1);
    const size_t count = static_cast<size_t>(std::min<uint64_t>(sizeof(sample), size - offset));
    if (!file.seek64(offset) || file.read(sample, count) != static_cast<int>(count)) {
      LOG_ERR("SLPFRM", "Cannot sample sleep picture");
      return false;
    }
    hash = fnv1a64(sample, count, hash);
    if (lastOffset == 0) break;
  }
  identity = hash;
  return file.seek(0);
}

bool open(const std::string& imagePath, const Key& key, HalFile& file, uint8_t& planes) {
  const std::string path = framePath(imagePath);
  if (!Storage.exists(path.c_str())) return false;
  file = Storage.open(path.c_str());
  Header header{};
  const bool valid = file && file.read(&header, sizeof(header)) == static_cast<int>(sizeof(header)) &&
                     memcmp(header.magic, MAGIC, sizeof(MAGIC)) == 0 && header.version == VERSION &&
                     header.planes > 0 && header.planes <= MAX_PLANES && header.planeBytes == key.planeBytes &&
                     header.variant == key.variant && header.source == key.source &&
                     file.fileSize64() == sizeof(header) + static_cast<uint64_t>(header.planes) * header.planeBytes;
  if (!valid) {
    file.close();
    return false;
  }
  planes = header.planes;
  return true;
}

void remove(const char* imagePath) {
  const std::string path = framePath(imagePath);
  if (Storage.exists(path.c_str()) && !Storage.remove(path.c_str())) {
    LOG_ERR("SLPFRM", "Cannot remove sleep frame: %s", path.c_str());
  }
}

Writer::Writer(const std::string& imagePath, const Key& key, const uint8_t planes)
    : path(framePath(imagePath)), planeBytes(key.planeBytes), remaining(planes) {
  if (!Storage.ensureDirectoryExists(FRAME_DIR) || !Storage.openFileForWrite("SLPFRM", (path + ".tmp").c_str(), file)) {
    LOG_ERR("SLPFRM", "Cannot create sleep frame: %s", path.c_str());
    return;
  }
  Header header{};
  memcpy(header.magic, MAGIC, sizeof(MAGIC));
  header.version = VERSION;
  header.planes = planes;
  header.planeBytes = planeBytes;
  header.variant = key.variant;
  header.source = key.source;
  ok = file.write(&header, sizeof(header)) == sizeof(header);
}

Writer::~Writer() {
  if (!file) return;
  file.close();
  Storage.remove((path + ".tmp").c_str());
}

void Writer::append(const uint8_t* plane) {
  if (!ok) return;
  ok = remaining > 0 && file.write(plane, planeBytes) == planeBytes;
  if (ok) --remaining;
}

bool Writer::commit() {
  if (!file) return false;
  const std::string temporary = path + ".tmp";
  ok = ok && remaining == 0 && file.sync();
  ok = file.close() && ok;
  // SdFat does not rename over an existing file. Losing power in between only costs a rebuild.
  if (ok && Storage.exists(path.c_str())) ok = Storage.remove(path.c_str());
  if (ok) ok = Storage.rename(temporary.c_str(), path.c_str());
  if (!ok) {
    LOG_ERR("SLPFRM", "Cannot save sleep frame: %s", path.c_str());
    Storage.remove(temporary.c_str());
  }
  return ok;
}

}  // namespace SleepFrameCache
