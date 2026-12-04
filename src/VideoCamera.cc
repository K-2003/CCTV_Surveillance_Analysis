
#include "VideoCamera.h"
#include <iomanip>
#include <sstream>

#include "inet/common/packet/Packet.h"
#include "inet/common/TimeTag_m.h"
#include "inet/networklayer/common/FragmentationTag_m.h"

using namespace omnetpp;
using namespace inet;

namespace cctv {

Define_Module(VideoCamera);

// ========================================
// CAMERA INITIALIZATION
// ========================================

void VideoCamera::initialize(int stage)
{
    UdpBasicApp::initialize(stage);

    if (stage == INITSTAGE_LOCAL)
    {
        cameraId = getParentModule()->getIndex();

        fragmentsPerFrame = par("fragmentsPerFrame");
        packetSize = par("messageLength").intValue();

        if (fragmentsPerFrame <= 0 || packetSize <= 0)
            throw cRuntimeError(
                "Invalid video configuration"
            );

        frameId = 0;
        fragmentIndex = 0;
        sequenceNumber = 0;

        totalFramesGenerated = 0;
        totalFragmentsSent = 0;
        totalBytesSent = 0;

        WATCH(cameraId);
        WATCH(frameId);
        WATCH(fragmentIndex);
        WATCH(totalFramesGenerated);
        WATCH(totalFragmentsSent);

        openFrameLog();

        EV_INFO << "Video Camera "
                << cameraId
                << " initialized successfully."
                << endl;
    }
}

// ========================================
// CREATE CSV LOG FILE
// ========================================

void VideoCamera::openFrameLog()
{
    std::string folder =
        par("logDirectory").stringValue();

    std::string filename =
        folder + "/camera_" +
        std::to_string(cameraId) +
        "_sent.csv";

    frameLog.open(filename, std::ios::out);

    if (!frameLog.is_open())
        throw cRuntimeError(
            "Cannot open camera log: %s",
            filename.c_str()
        );

    frameLog << std::setprecision(17);

    frameLog
        << "camera_id,"
        << "frame_id,"
        << "fragment_index,"
        << "fragment_count,"
        << "sequence_number,"
        << "payload_size,"
        << "capture_time,"
        << "send_time\n";
}

// ========================================
// LOG TRANSMITTED VIDEO FRAGMENT
// ========================================

void VideoCamera::logFrame()
{
    frameLog
        << cameraId << ","
        << frameId << ","
        << fragmentIndex << ","
        << fragmentsPerFrame << ","
        << sequenceNumber << ","
        << packetSize << ","
        << frameCaptureTime.dbl() << ","
        << simTime().dbl() << "\n";
}

// ========================================
// GENERATE AND SEND VIDEO PACKETS
// ========================================

void VideoCamera::sendPacket()
{
    // Start a new simulated video frame
    if (fragmentIndex == 0)
    {
        frameCaptureTime = simTime();

        totalFramesGenerated++;
    }

    // Create unique packet name
    std::ostringstream packetNameStream;

    packetNameStream
        << "Camera-" << cameraId
        << "-Frame-" << frameId
        << "-Fragment-" << fragmentIndex;

    auto packet = new Packet(
        packetNameStream.str().c_str()
    );

    // Create video packet information
    const auto& videoData =
        makeShared<VideoPacket>();

    videoData->setChunkLength(B(packetSize));

    videoData->setCameraId(cameraId);

    videoData->setFrameId(frameId);

    videoData->setSequenceNumber(
        sequenceNumber
    );

    videoData->setFragmentIndex(
        fragmentIndex
    );

    videoData->setFragmentCount(
        fragmentsPerFrame
    );

    videoData->setFrameSize(
        fragmentsPerFrame * packetSize
    );

    videoData->setPayloadSize(packetSize);

    videoData->setFrameCaptureTime(
        frameCaptureTime
    );

    videoData->setSendTime(simTime());

    // Timestamp for end-to-end delay
    videoData->addTag<CreationTimeTag>()
        ->setCreationTime(simTime());

    packet->insertAtBack(videoData);

    // Prevent IP fragmentation if configured
    if (dontFragment)
    {
        packet->addTag<FragmentationReq>()
            ->setDontFragment(true);
    }

    // Record fragment before transmission
    logFrame();

    // Resolve destination
    L3Address destination = chooseDestAddr();

    emit(registerSignal("packetSent"), packet);

    // Send packet using UDP
    socket.sendTo(
        packet,
        destination,
        destPort
    );

    // Update counters
    numSent++;

    totalFragmentsSent++;

    totalBytesSent += packetSize;

    sequenceNumber++;

    fragmentIndex++;

    // Move to the next frame
    if (fragmentIndex >= fragmentsPerFrame)
    {
        fragmentIndex = 0;

        frameId++;
    }
}

// ========================================
// FINAL CAMERA STATISTICS
// ========================================

void VideoCamera::finish()
{
    UdpBasicApp::finish();

    recordScalar(
        "totalFramesGenerated",
        totalFramesGenerated
    );

    recordScalar(
        "totalFramesFullySent",
        frameId
    );

    recordScalar(
        "totalFragmentsSent",
        totalFragmentsSent
    );

    recordScalar(
        "totalVideoBytesSent",
        totalBytesSent
    );

    EV_INFO
        << "Camera " << cameraId
        << " | Frames started: "
        << totalFramesGenerated
        << " | Complete frames sent: "
        << frameId
        << " | Fragments sent: "
        << totalFragmentsSent
        << endl;

    if (frameLog.is_open())
    {
        frameLog.flush();
        frameLog.close();
    }
}

// ========================================
// DESTRUCTOR
// ========================================

VideoCamera::~VideoCamera()
{
    if (frameLog.is_open())
    {
        frameLog.close();
    }
}

} // namespace cctv
