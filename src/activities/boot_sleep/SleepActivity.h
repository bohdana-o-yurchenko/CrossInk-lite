#pragma once
#include <string>
#include <utility>

#include "ChargingBookPreparation.h"
#include "SleepFrameCache.h"
#include "activities/Activity.h"

class Bitmap;

class SleepActivity final : public Activity {
 public:
  explicit SleepActivity(GfxRenderer& renderer, MappedInputManager& mappedInput, bool canSnapshotOverlayBackground,
                         std::string currentBookPath = {}, bool fromTimeout = false,
                         GfxRenderer::Orientation sleepPopupOrientation = GfxRenderer::Orientation::Portrait,
                         bool preserveSleepFrame = false)
      : Activity("Sleep", renderer, mappedInput),
        canSnapshotOverlayBackground(canSnapshotOverlayBackground),
        currentBookPath(std::move(currentBookPath)),
        fromTimeout(fromTimeout),
        sleepPopupOrientation(sleepPopupOrientation),
        preserveSleepFrame(preserveSleepFrame) {}
  void onEnter() override;
  void showSleepPopup();
  void paintSleepScreen();
  bool needsPreparationSnapshot() const;
  void finishChargingScreen(bool showedIndicator) { cleanPreparationFrame = showedIndicator; }
  void setChargingPreparation(ChargingBookPreparation* job) { preparation = job; }
  void discardSavedBackground() {
    quickResumeBackgroundAvailable = false;
    overlayBackgroundAvailable = false;
  }
  void render(RenderLock&&) override {
    if (preparation) preparation->render(renderer, preserveSleepFrame ? nullptr : this);
  }
  // Whether this screen is independent of the outgoing activity's saves.
  bool rendersBeforeExit() const;
  bool hasMonochromeFrame() const { return monochromeFrame; }
  struct CancelCheck {
    bool (*cancelled)(void*);
    void* context;
  };
  // Choose the next custom picture and save its finished screen, so the next
  // sleep only has to load it. Overwrites the framebuffer, not the panel.
  void prepareNextSleepPicture(const CancelCheck& cancel) const;

 private:
#ifdef SIMULATOR
  friend struct UpstreamFeatureSmokeTest;
#endif
  mutable std::string preparationArtwork;          // Reuse a shuffled image for the final sleep frame.
  ChargingBookPreparation* preparation = nullptr;  // Borrowed only while goToSleep waits.
  void drawIndexingLabel() const;
  void displayMonochromeSleepScreen() const;
  void copySleepGrayPlane() const;
  void renderDefaultSleepScreen() const;
  void renderCustomSleepScreen() const;
  // With offscreen set, only saves the finished screen and shows nothing.
  bool renderCustomSleepBmp(const std::string& path, const CancelCheck* offscreen = nullptr) const;
  SleepFrameCache::Key sleepFrameKey(uint64_t source) const;
  bool showCachedSleepFrame(const std::string& path, const SleepFrameCache::Key& key) const;
  void renderCoverSleepScreen() const;
  void renderReadingStatsSleepScreen() const;
  void renderMinimalSleepScreen() const;
  void renderMinimalStatsSleepScreen() const;
  void renderDashboardSleepScreen() const;
  struct BitmapPlacement {
    int x, y, width, height;
    float cropX, cropY;
  };
  BitmapPlacement prepareSleepBitmap(Bitmap& bitmap) const;
  bool drawSleepBitmap(Bitmap& bitmap, const BitmapPlacement& placement) const;
  uint8_t sleepPlaneCount(const Bitmap& bitmap) const;
  bool prepareSleepPlanes(Bitmap& bitmap, SleepFrameCache::Writer& frame, const CancelCheck& cancel) const;
  // loadPlane fills the framebuffer with the next plane; showSleepPlanes sends it to the panel.
  bool showSleepPlanes(uint8_t planes, bool (*loadPlane)(void*), void* context) const;
  bool renderBitmapSleepScreen(Bitmap& bitmap, SleepFrameCache::Writer* frame = nullptr) const;
  void renderLastScreenSleepScreen() const;
  void renderBlankSleepScreen() const;
  void renderOverlaySleepScreen(Bitmap* cover = nullptr) const;
  mutable bool monochromeFrame = false;
  bool canSnapshotOverlayBackground = false;
  bool overlayBackgroundAvailable = false;
  bool quickResumeBackgroundAvailable = true;
  bool sleepPopupShown = false;
  bool cleanPreparationFrame = false;
  std::string currentBookPath;
  bool fromTimeout = false;
  GfxRenderer::Orientation sleepPopupOrientation = GfxRenderer::Orientation::Portrait;
  bool preserveSleepFrame;
};
