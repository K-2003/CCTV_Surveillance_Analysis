
import inet.common.INETDefs;
import inet.common.packet.chunk.Chunk;

namespace inet;

class VideoPacket extends FieldsChunk
{
    // Unique camera identification
    int cameraId = -1;

    // Video frame identification
    int frameId = -1;

    // Packet sequence number
    int sequenceNumber = -1;

    // Fragment identification
    int fragmentIndex = 0;
    int fragmentCount = 1;

    // Size of original video frame
    int frameSize = 0;

    // Size of current fragment
    int payloadSize = 0;

    // Frame generation time
    simtime_t frameCaptureTime;

    // Packet transmission time
    simtime_t sendTime;
}
