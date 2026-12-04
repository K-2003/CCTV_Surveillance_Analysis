
#ifndef VIDEOCAMERA_H
#define VIDEOCAMERA_H

#include <omnetpp.h>
#include <fstream>
#include <string>

#include "inet/applications/udpapp/UdpBasicApp.h"
#include "VideoPacket_m.h"

namespace cctv {

class VideoCamera : public inet::UdpBasicApp
{
protected:

    // Camera identification
    int cameraId = -1;

    // Video configuration
    int fragmentsPerFrame = 20;
    int packetSize = 1200;

    // Video frame tracking
    int frameId = 0;
    int fragmentIndex = 0;
    int sequenceNumber = 0;

    // Performance counters
    long totalFramesGenerated = 0;
    long totalFragmentsSent = 0;
    long long totalBytesSent = 0;

    // Frame capture timestamp
    omnetpp::simtime_t frameCaptureTime;

    // Output file for frame transmission records
    std::ofstream frameLog;

protected:

    // Initialize the camera
    virtual void initialize(int stage) override;

    // Generate and transmit a video fragment
    virtual void sendPacket() override;

    // Record final camera statistics
    virtual void finish() override;

    // Open the frame transmission log
    void openFrameLog();

    // Record generated frame information
    void logFrame();

public:

    VideoCamera() = default;

    virtual ~VideoCamera() override;

};

} // namespace cctv

#endif
