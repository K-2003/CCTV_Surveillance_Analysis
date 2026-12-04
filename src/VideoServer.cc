
#include "VideoServer.h"
#include <iomanip>

#include "inet/common/packet/Packet.h"

using namespace omnetpp;
using namespace inet;

namespace cctv {

Define_Module(VideoServer);

// ========================================
// SERVER INITIALIZATION
// ========================================

void VideoServer::initialize(int stage)
{
    UdpSink::initialize(stage);

    if (stage == INITSTAGE_LOCAL)
    {
        serverId = isVector() ? getIndex() : 0;

        totalFragmentsReceived = 0;
        totalCompleteFrames = 0;
        totalIncompleteFrames = 0;
        duplicateFragments = 0;
        totalBytesReceived = 0;
        totalPacketDelay = 0.0;

        WATCH(serverId);
        WATCH(totalFragmentsReceived);
        WATCH(totalCompleteFrames);
        WATCH(duplicateFragments);

        openLogs();

        EV_INFO
            << "Video server initialized: "
            << serverId
            << endl;
    }
}

// ========================================
// CREATE CSV LOG FILES
// ========================================

void VideoServer::openLogs()
{
    std::string folder =
        par("logDirectory").stringValue();


    std::string receivedFile =
        folder + "/server_" +
        std::to_string(serverId) +
        "_received.csv";

    std::string statusFile =
        folder + "/server_"      +
        std::to_string(serverId) +
        "_frame_status.csv";

    receiveLog.open(
        receivedFile,
        std::ios::out
    );

    frameStatusLog.open(
        statusFile,
        std::ios::out
    );

    if (!receiveLog.is_open() ||
        !frameStatusLog.is_open())
    {
        throw cRuntimeError(
            "Unable to open video server logs"
        );
    }

    receiveLog << std::setprecision(17);

    receiveLog
        << "camera_id,"
        << "frame_id,"
        << "fragment_index,"
        << "fragment_count,"
        << "sequence_number,"
        << "payload_size,"
        << "capture_time,"
        << "send_time,"
        << "receive_time,"
        << "delay_ms,"
        << "duplicate\n";

    frameStatusLog
        << "camera_id,"
        << "frame_id,"
        << "expected_fragments,"
        << "received_fragments,"
        << "missing_fragments,"
        << "status\n";
}

// ========================================
// PROCESS RECEIVED VIDEO PACKET
// ========================================

void VideoServer::processPacket(Packet *packet)
{
    // Extract video metadata
    const auto& video =
        packet->peekAtFront<VideoPacket>();

    int cameraId =
        video->getCameraId();

    int frameId =
        video->getFrameId();

    int fragmentIndex =
        video->getFragmentIndex();

    int fragmentCount =
        video->getFragmentCount();

    int payloadSize =
        video->getPayloadSize();

    // Validate received metadata
    if (cameraId < 0 ||
        frameId < 0 ||
        fragmentCount <= 0 ||
        fragmentIndex < 0 ||
        fragmentIndex >= fragmentCount ||
        payloadSize <= 0)
    {
        delete packet;

        throw cRuntimeError(
            "Invalid video fragment metadata"
        );
    }

    // Calculate packet end-to-end delay
    double packetDelay =
        (simTime() - video->getSendTime())
        .dbl() * 1000.0;

    // Find the corresponding video frame
    auto frameKey =
        std::make_pair(cameraId, frameId);

    FrameInfo& frame =
        frameBuffer[frameKey];

    if (frame.expectedFragments == 0)
    {
        frame.expectedFragments =
            fragmentCount;
    }

    if (frame.expectedFragments != fragmentCount)
    {
        delete packet;

        throw cRuntimeError(
            "Inconsistent fragment count"
        );
    }

    // Insert unique fragment index
    bool inserted =
        frame.receivedFragments
        .insert(fragmentIndex).second;

    if (!inserted)
    {
        duplicateFragments++;
    }

    // Update packet statistics
    totalFragmentsReceived++;

    totalBytesReceived += payloadSize;

    totalPacketDelay += packetDelay;

    // Record received fragment
    receiveLog
        << cameraId << ","
        << frameId << ","
        << fragmentIndex << ","
        << fragmentCount << ","
        << video->getSequenceNumber() << ","
        << payloadSize << ","
        << video->getFrameCaptureTime().dbl() << ","
        << video->getSendTime().dbl() << ","
        << simTime().dbl() << ","
        << packetDelay << ","
        << (inserted ? 0 : 1) << "\n";

    // Check whether the frame is complete
    if (!frame.completed &&
        frame.receivedFragments.size() ==
        static_cast<size_t>(
            frame.expectedFragments
        ))
    {
        frame.completed = true;

        totalCompleteFrames++;

        EV_INFO
            << "Complete video frame: "
            << frameId
            << " from camera "
            << cameraId
            << endl;
    }

    // Preserve INET's existing packet
    // reception statistics and cleanup
    UdpSink::processPacket(packet);
}

// ========================================
// WRITE FRAME STATUS
// ========================================

void VideoServer::writeFrameStatus()
{
    totalIncompleteFrames = 0;

    for (const auto& entry : frameBuffer)
    {
        int cameraId =
            entry.first.first;

        int frameId =
            entry.first.second;

        const FrameInfo& frame =
            entry.second;

        int received =
            static_cast<int>(
                frame.receivedFragments.size()
            );

        int missing =
            frame.expectedFragments - received;

        if (!frame.completed)
        {
            totalIncompleteFrames++;
        }

        frameStatusLog
            << cameraId << ","
            << frameId << ","
            << frame.expectedFragments << ","
            << received << ","
            << missing << ","
            << (frame.completed ?
                "COMPLETE" : "INCOMPLETE")
            << "\n";
    }
}

// ========================================
// FINAL SIMULATION STATISTICS
// ========================================

void VideoServer::finish()
{
    UdpSink::finish();

    writeFrameStatus();

    double averageDelay = 0.0;

    if (totalFragmentsReceived > 0)
    {
        averageDelay =
            totalPacketDelay /
            totalFragmentsReceived;
    }

    recordScalar(
        "totalFragmentsReceived",
        totalFragmentsReceived
    );

    recordScalar(
        "totalCompleteFrames",
        totalCompleteFrames
    );

    recordScalar(
        "totalIncompleteObservedFrames",
        totalIncompleteFrames
    );

    recordScalar(
        "duplicateFragments",
        duplicateFragments
    );

    recordScalar(
        "totalVideoBytesReceived",
        totalBytesReceived
    );

    recordScalar(
        "averagePacketDelayMs",
        averageDelay
    );

    EV_INFO
        << "===== VIDEO SERVER RESULTS ====="
        << endl
        << "Fragments received: "
        << totalFragmentsReceived
        << endl
        << "Complete frames: "
        << totalCompleteFrames
        << endl
        << "Incomplete observed frames: "
        << totalIncompleteFrames
        << endl
        << "Average packet delay: "
        << averageDelay
        << " ms"
        << endl;

    if (receiveLog.is_open())
    {
        receiveLog.flush();
        receiveLog.close();
    }

    if (frameStatusLog.is_open())
    {
        frameStatusLog.flush();
        frameStatusLog.close();
    }
}

// ========================================
// DESTRUCTOR
// ========================================

VideoServer::~VideoServer()
{
    if (receiveLog.is_open())
    {
        receiveLog.close();
    }

    if (frameStatusLog.is_open())
    {
        frameStatusLog.close();
    }
}

} // namespace cctv
