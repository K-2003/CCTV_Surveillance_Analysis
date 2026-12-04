
#ifndef VIDEOSERVER_H
#define VIDEOSERVER_H

#include <omnetpp.h>
#include <fstream>
#include <string>
#include <map>
#include <set>
#include <utility>

#include "inet/applications/udpapp/UdpSink.h"
#include "VideoPacket_m.h"

namespace cctv {

class VideoServer : public inet::UdpSink
{
protected:

    // Server application identification
    int serverId = 0;

    // Information about each video frame
    struct FrameInfo
    {
        int expectedFragments = 0;

        std::set<int> receivedFragments;

        bool completed = false;
    };

    // Key = camera ID and frame ID
    std::map<
        std::pair<int, int>,
        FrameInfo
    > frameBuffer;

    // Performance counters
    long totalFragmentsReceived = 0;

    long totalCompleteFrames = 0;

    long totalIncompleteFrames = 0;

    long duplicateFragments = 0;

    long long totalBytesReceived = 0;

    double totalPacketDelay = 0.0;

    // Output files
    std::ofstream receiveLog;

    std::ofstream frameStatusLog;

protected:

    // Initialize receiver
    virtual void initialize(int stage) override;

    // Process received video packets
    virtual void processPacket(
        inet::Packet *packet
    ) override;

    // Record simulation statistics
    virtual void finish() override;

    // Create CSV files
    void openLogs();

    // Write final frame status
    void writeFrameStatus();

public:

    VideoServer() = default;

    virtual ~VideoServer() override;
};

} // namespace cctv

#endif
