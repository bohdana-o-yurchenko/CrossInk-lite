#pragma once

#include <HalStorage.h>

#include <cstddef>
#include <cstdint>
#include <string>

// Finished custom sleep screens, one file per picture. A file holds the exact
// framebuffer planes sent to the panel, so showing a picture again needs neither
// a decode nor another framebuffer. Files are disposable and rebuild on demand.
namespace SleepFrameCache {

struct Key {
  uint64_t source = 0;   // sourceIdentity() of the picture
  uint32_t variant = 0;  // everything else that changes the planes: screen, sizing, filter, panel mode
  uint32_t planeBytes = 0;
};

// Size, date and evenly spread samples instead of every byte. Replacements made
// through the firmware are covered by remove(), whatever their content.
bool sourceIdentity(HalFile& file, uint64_t& identity);

// Opens a complete frame made for this key and leaves it at the first plane.
bool open(const std::string& imagePath, const Key& key, HalFile& file, uint8_t& planes);

void remove(const char* imagePath);

// Writes a frame to a temporary file. Nothing is published unless commit()
// succeeds; a failed or abandoned write leaves no partial frame behind.
class Writer {
 public:
  Writer(const std::string& imagePath, const Key& key, uint8_t planes);
  ~Writer();
  Writer(const Writer&) = delete;
  Writer& operator=(const Writer&) = delete;
  void append(const uint8_t* plane);
  bool commit();

 private:
  std::string path;
  HalFile file;
  uint32_t planeBytes;
  uint8_t remaining;
  bool ok = false;
};

}  // namespace SleepFrameCache
