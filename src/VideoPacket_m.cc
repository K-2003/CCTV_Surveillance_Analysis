//
// Generated file, do not edit! Created by opp_msgtool 6.0 from VideoPacket.msg.
//

// Disable warnings about unused variables, empty switch stmts, etc:
#ifdef _MSC_VER
#  pragma warning(disable:4101)
#  pragma warning(disable:4065)
#endif

#if defined(__clang__)
#  pragma clang diagnostic ignored "-Wshadow"
#  pragma clang diagnostic ignored "-Wconversion"
#  pragma clang diagnostic ignored "-Wunused-parameter"
#  pragma clang diagnostic ignored "-Wc++98-compat"
#  pragma clang diagnostic ignored "-Wunreachable-code-break"
#  pragma clang diagnostic ignored "-Wold-style-cast"
#elif defined(__GNUC__)
#  pragma GCC diagnostic ignored "-Wshadow"
#  pragma GCC diagnostic ignored "-Wconversion"
#  pragma GCC diagnostic ignored "-Wunused-parameter"
#  pragma GCC diagnostic ignored "-Wold-style-cast"
#  pragma GCC diagnostic ignored "-Wsuggest-attribute=noreturn"
#  pragma GCC diagnostic ignored "-Wfloat-conversion"
#endif

#include <iostream>
#include <sstream>
#include <memory>
#include <type_traits>
#include "VideoPacket_m.h"

namespace omnetpp {

// Template pack/unpack rules. They are declared *after* a1l type-specific pack functions for multiple reasons.
// They are in the omnetpp namespace, to allow them to be found by argument-dependent lookup via the cCommBuffer argument

// Packing/unpacking an std::vector
template<typename T, typename A>
void doParsimPacking(omnetpp::cCommBuffer *buffer, const std::vector<T,A>& v)
{
    int n = v.size();
    doParsimPacking(buffer, n);
    for (int i = 0; i < n; i++)
        doParsimPacking(buffer, v[i]);
}

template<typename T, typename A>
void doParsimUnpacking(omnetpp::cCommBuffer *buffer, std::vector<T,A>& v)
{
    int n;
    doParsimUnpacking(buffer, n);
    v.resize(n);
    for (int i = 0; i < n; i++)
        doParsimUnpacking(buffer, v[i]);
}

// Packing/unpacking an std::list
template<typename T, typename A>
void doParsimPacking(omnetpp::cCommBuffer *buffer, const std::list<T,A>& l)
{
    doParsimPacking(buffer, (int)l.size());
    for (typename std::list<T,A>::const_iterator it = l.begin(); it != l.end(); ++it)
        doParsimPacking(buffer, (T&)*it);
}

template<typename T, typename A>
void doParsimUnpacking(omnetpp::cCommBuffer *buffer, std::list<T,A>& l)
{
    int n;
    doParsimUnpacking(buffer, n);
    for (int i = 0; i < n; i++) {
        l.push_back(T());
        doParsimUnpacking(buffer, l.back());
    }
}

// Packing/unpacking an std::set
template<typename T, typename Tr, typename A>
void doParsimPacking(omnetpp::cCommBuffer *buffer, const std::set<T,Tr,A>& s)
{
    doParsimPacking(buffer, (int)s.size());
    for (typename std::set<T,Tr,A>::const_iterator it = s.begin(); it != s.end(); ++it)
        doParsimPacking(buffer, *it);
}

template<typename T, typename Tr, typename A>
void doParsimUnpacking(omnetpp::cCommBuffer *buffer, std::set<T,Tr,A>& s)
{
    int n;
    doParsimUnpacking(buffer, n);
    for (int i = 0; i < n; i++) {
        T x;
        doParsimUnpacking(buffer, x);
        s.insert(x);
    }
}

// Packing/unpacking an std::map
template<typename K, typename V, typename Tr, typename A>
void doParsimPacking(omnetpp::cCommBuffer *buffer, const std::map<K,V,Tr,A>& m)
{
    doParsimPacking(buffer, (int)m.size());
    for (typename std::map<K,V,Tr,A>::const_iterator it = m.begin(); it != m.end(); ++it) {
        doParsimPacking(buffer, it->first);
        doParsimPacking(buffer, it->second);
    }
}

template<typename K, typename V, typename Tr, typename A>
void doParsimUnpacking(omnetpp::cCommBuffer *buffer, std::map<K,V,Tr,A>& m)
{
    int n;
    doParsimUnpacking(buffer, n);
    for (int i = 0; i < n; i++) {
        K k; V v;
        doParsimUnpacking(buffer, k);
        doParsimUnpacking(buffer, v);
        m[k] = v;
    }
}

// Default pack/unpack function for arrays
template<typename T>
void doParsimArrayPacking(omnetpp::cCommBuffer *b, const T *t, int n)
{
    for (int i = 0; i < n; i++)
        doParsimPacking(b, t[i]);
}

template<typename T>
void doParsimArrayUnpacking(omnetpp::cCommBuffer *b, T *t, int n)
{
    for (int i = 0; i < n; i++)
        doParsimUnpacking(b, t[i]);
}

// Default rule to prevent compiler from choosing base class' doParsimPacking() function
template<typename T>
void doParsimPacking(omnetpp::cCommBuffer *, const T& t)
{
    throw omnetpp::cRuntimeError("Parsim error: No doParsimPacking() function for type %s", omnetpp::opp_typename(typeid(t)));
}

template<typename T>
void doParsimUnpacking(omnetpp::cCommBuffer *, T& t)
{
    throw omnetpp::cRuntimeError("Parsim error: No doParsimUnpacking() function for type %s", omnetpp::opp_typename(typeid(t)));
}

}  // namespace omnetpp

namespace inet {

Register_Class(VideoPacket)

VideoPacket::VideoPacket() : ::inet::FieldsChunk()
{
}

VideoPacket::VideoPacket(const VideoPacket& other) : ::inet::FieldsChunk(other)
{
    copy(other);
}

VideoPacket::~VideoPacket()
{
}

VideoPacket& VideoPacket::operator=(const VideoPacket& other)
{
    if (this == &other) return *this;
    ::inet::FieldsChunk::operator=(other);
    copy(other);
    return *this;
}

void VideoPacket::copy(const VideoPacket& other)
{
    this->cameraId = other.cameraId;
    this->frameId = other.frameId;
    this->sequenceNumber = other.sequenceNumber;
    this->fragmentIndex = other.fragmentIndex;
    this->fragmentCount = other.fragmentCount;
    this->frameSize = other.frameSize;
    this->payloadSize = other.payloadSize;
    this->frameCaptureTime = other.frameCaptureTime;
    this->sendTime = other.sendTime;
}

void VideoPacket::parsimPack(omnetpp::cCommBuffer *b) const
{
    ::inet::FieldsChunk::parsimPack(b);
    doParsimPacking(b,this->cameraId);
    doParsimPacking(b,this->frameId);
    doParsimPacking(b,this->sequenceNumber);
    doParsimPacking(b,this->fragmentIndex);
    doParsimPacking(b,this->fragmentCount);
    doParsimPacking(b,this->frameSize);
    doParsimPacking(b,this->payloadSize);
    doParsimPacking(b,this->frameCaptureTime);
    doParsimPacking(b,this->sendTime);
}

void VideoPacket::parsimUnpack(omnetpp::cCommBuffer *b)
{
    ::inet::FieldsChunk::parsimUnpack(b);
    doParsimUnpacking(b,this->cameraId);
    doParsimUnpacking(b,this->frameId);
    doParsimUnpacking(b,this->sequenceNumber);
    doParsimUnpacking(b,this->fragmentIndex);
    doParsimUnpacking(b,this->fragmentCount);
    doParsimUnpacking(b,this->frameSize);
    doParsimUnpacking(b,this->payloadSize);
    doParsimUnpacking(b,this->frameCaptureTime);
    doParsimUnpacking(b,this->sendTime);
}

int VideoPacket::getCameraId() const
{
    return this->cameraId;
}

void VideoPacket::setCameraId(int cameraId)
{
    handleChange();
    this->cameraId = cameraId;
}

int VideoPacket::getFrameId() const
{
    return this->frameId;
}

void VideoPacket::setFrameId(int frameId)
{
    handleChange();
    this->frameId = frameId;
}

int VideoPacket::getSequenceNumber() const
{
    return this->sequenceNumber;
}

void VideoPacket::setSequenceNumber(int sequenceNumber)
{
    handleChange();
    this->sequenceNumber = sequenceNumber;
}

int VideoPacket::getFragmentIndex() const
{
    return this->fragmentIndex;
}

void VideoPacket::setFragmentIndex(int fragmentIndex)
{
    handleChange();
    this->fragmentIndex = fragmentIndex;
}

int VideoPacket::getFragmentCount() const
{
    return this->fragmentCount;
}

void VideoPacket::setFragmentCount(int fragmentCount)
{
    handleChange();
    this->fragmentCount = fragmentCount;
}

int VideoPacket::getFrameSize() const
{
    return this->frameSize;
}

void VideoPacket::setFrameSize(int frameSize)
{
    handleChange();
    this->frameSize = frameSize;
}

int VideoPacket::getPayloadSize() const
{
    return this->payloadSize;
}

void VideoPacket::setPayloadSize(int payloadSize)
{
    handleChange();
    this->payloadSize = payloadSize;
}

::omnetpp::simtime_t VideoPacket::getFrameCaptureTime() const
{
    return this->frameCaptureTime;
}

void VideoPacket::setFrameCaptureTime(::omnetpp::simtime_t frameCaptureTime)
{
    handleChange();
    this->frameCaptureTime = frameCaptureTime;
}

::omnetpp::simtime_t VideoPacket::getSendTime() const
{
    return this->sendTime;
}

void VideoPacket::setSendTime(::omnetpp::simtime_t sendTime)
{
    handleChange();
    this->sendTime = sendTime;
}

class VideoPacketDescriptor : public omnetpp::cClassDescriptor
{
  private:
    mutable const char **propertyNames;
    enum FieldConstants {
        FIELD_cameraId,
        FIELD_frameId,
        FIELD_sequenceNumber,
        FIELD_fragmentIndex,
        FIELD_fragmentCount,
        FIELD_frameSize,
        FIELD_payloadSize,
        FIELD_frameCaptureTime,
        FIELD_sendTime,
    };
  public:
    VideoPacketDescriptor();
    virtual ~VideoPacketDescriptor();

    virtual bool doesSupport(omnetpp::cObject *obj) const override;
    virtual const char **getPropertyNames() const override;
    virtual const char *getProperty(const char *propertyName) const override;
    virtual int getFieldCount() const override;
    virtual const char *getFieldName(int field) const override;
    virtual int findField(const char *fieldName) const override;
    virtual unsigned int getFieldTypeFlags(int field) const override;
    virtual const char *getFieldTypeString(int field) const override;
    virtual const char **getFieldPropertyNames(int field) const override;
    virtual const char *getFieldProperty(int field, const char *propertyName) const override;
    virtual int getFieldArraySize(omnetpp::any_ptr object, int field) const override;
    virtual void setFieldArraySize(omnetpp::any_ptr object, int field, int size) const override;

    virtual const char *getFieldDynamicTypeString(omnetpp::any_ptr object, int field, int i) const override;
    virtual std::string getFieldValueAsString(omnetpp::any_ptr object, int field, int i) const override;
    virtual void setFieldValueAsString(omnetpp::any_ptr object, int field, int i, const char *value) const override;
    virtual omnetpp::cValue getFieldValue(omnetpp::any_ptr object, int field, int i) const override;
    virtual void setFieldValue(omnetpp::any_ptr object, int field, int i, const omnetpp::cValue& value) const override;

    virtual const char *getFieldStructName(int field) const override;
    virtual omnetpp::any_ptr getFieldStructValuePointer(omnetpp::any_ptr object, int field, int i) const override;
    virtual void setFieldStructValuePointer(omnetpp::any_ptr object, int field, int i, omnetpp::any_ptr ptr) const override;
};

Register_ClassDescriptor(VideoPacketDescriptor)

VideoPacketDescriptor::VideoPacketDescriptor() : omnetpp::cClassDescriptor(omnetpp::opp_typename(typeid(inet::VideoPacket)), "inet::FieldsChunk")
{
    propertyNames = nullptr;
}

VideoPacketDescriptor::~VideoPacketDescriptor()
{
    delete[] propertyNames;
}

bool VideoPacketDescriptor::doesSupport(omnetpp::cObject *obj) const
{
    return dynamic_cast<VideoPacket *>(obj)!=nullptr;
}

const char **VideoPacketDescriptor::getPropertyNames() const
{
    if (!propertyNames) {
        static const char *names[] = {  nullptr };
        omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
        const char **baseNames = base ? base->getPropertyNames() : nullptr;
        propertyNames = mergeLists(baseNames, names);
    }
    return propertyNames;
}

const char *VideoPacketDescriptor::getProperty(const char *propertyName) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    return base ? base->getProperty(propertyName) : nullptr;
}

int VideoPacketDescriptor::getFieldCount() const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    return base ? 9+base->getFieldCount() : 9;
}

unsigned int VideoPacketDescriptor::getFieldTypeFlags(int field) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldTypeFlags(field);
        field -= base->getFieldCount();
    }
    static unsigned int fieldTypeFlags[] = {
        FD_ISEDITABLE,    // FIELD_cameraId
        FD_ISEDITABLE,    // FIELD_frameId
        FD_ISEDITABLE,    // FIELD_sequenceNumber
        FD_ISEDITABLE,    // FIELD_fragmentIndex
        FD_ISEDITABLE,    // FIELD_fragmentCount
        FD_ISEDITABLE,    // FIELD_frameSize
        FD_ISEDITABLE,    // FIELD_payloadSize
        FD_ISEDITABLE,    // FIELD_frameCaptureTime
        FD_ISEDITABLE,    // FIELD_sendTime
    };
    return (field >= 0 && field < 9) ? fieldTypeFlags[field] : 0;
}

const char *VideoPacketDescriptor::getFieldName(int field) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldName(field);
        field -= base->getFieldCount();
    }
    static const char *fieldNames[] = {
        "cameraId",
        "frameId",
        "sequenceNumber",
        "fragmentIndex",
        "fragmentCount",
        "frameSize",
        "payloadSize",
        "frameCaptureTime",
        "sendTime",
    };
    return (field >= 0 && field < 9) ? fieldNames[field] : nullptr;
}

int VideoPacketDescriptor::findField(const char *fieldName) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    int baseIndex = base ? base->getFieldCount() : 0;
    if (strcmp(fieldName, "cameraId") == 0) return baseIndex + 0;
    if (strcmp(fieldName, "frameId") == 0) return baseIndex + 1;
    if (strcmp(fieldName, "sequenceNumber") == 0) return baseIndex + 2;
    if (strcmp(fieldName, "fragmentIndex") == 0) return baseIndex + 3;
    if (strcmp(fieldName, "fragmentCount") == 0) return baseIndex + 4;
    if (strcmp(fieldName, "frameSize") == 0) return baseIndex + 5;
    if (strcmp(fieldName, "payloadSize") == 0) return baseIndex + 6;
    if (strcmp(fieldName, "frameCaptureTime") == 0) return baseIndex + 7;
    if (strcmp(fieldName, "sendTime") == 0) return baseIndex + 8;
    return base ? base->findField(fieldName) : -1;
}

const char *VideoPacketDescriptor::getFieldTypeString(int field) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldTypeString(field);
        field -= base->getFieldCount();
    }
    static const char *fieldTypeStrings[] = {
        "int",    // FIELD_cameraId
        "int",    // FIELD_frameId
        "int",    // FIELD_sequenceNumber
        "int",    // FIELD_fragmentIndex
        "int",    // FIELD_fragmentCount
        "int",    // FIELD_frameSize
        "int",    // FIELD_payloadSize
        "omnetpp::simtime_t",    // FIELD_frameCaptureTime
        "omnetpp::simtime_t",    // FIELD_sendTime
    };
    return (field >= 0 && field < 9) ? fieldTypeStrings[field] : nullptr;
}

const char **VideoPacketDescriptor::getFieldPropertyNames(int field) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldPropertyNames(field);
        field -= base->getFieldCount();
    }
    switch (field) {
        default: return nullptr;
    }
}

const char *VideoPacketDescriptor::getFieldProperty(int field, const char *propertyName) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldProperty(field, propertyName);
        field -= base->getFieldCount();
    }
    switch (field) {
        default: return nullptr;
    }
}

int VideoPacketDescriptor::getFieldArraySize(omnetpp::any_ptr object, int field) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldArraySize(object, field);
        field -= base->getFieldCount();
    }
    VideoPacket *pp = omnetpp::fromAnyPtr<VideoPacket>(object); (void)pp;
    switch (field) {
        default: return 0;
    }
}

void VideoPacketDescriptor::setFieldArraySize(omnetpp::any_ptr object, int field, int size) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount()){
            base->setFieldArraySize(object, field, size);
            return;
        }
        field -= base->getFieldCount();
    }
    VideoPacket *pp = omnetpp::fromAnyPtr<VideoPacket>(object); (void)pp;
    switch (field) {
        default: throw omnetpp::cRuntimeError("Cannot set array size of field %d of class 'VideoPacket'", field);
    }
}

const char *VideoPacketDescriptor::getFieldDynamicTypeString(omnetpp::any_ptr object, int field, int i) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldDynamicTypeString(object,field,i);
        field -= base->getFieldCount();
    }
    VideoPacket *pp = omnetpp::fromAnyPtr<VideoPacket>(object); (void)pp;
    switch (field) {
        default: return nullptr;
    }
}

std::string VideoPacketDescriptor::getFieldValueAsString(omnetpp::any_ptr object, int field, int i) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldValueAsString(object,field,i);
        field -= base->getFieldCount();
    }
    VideoPacket *pp = omnetpp::fromAnyPtr<VideoPacket>(object); (void)pp;
    switch (field) {
        case FIELD_cameraId: return long2string(pp->getCameraId());
        case FIELD_frameId: return long2string(pp->getFrameId());
        case FIELD_sequenceNumber: return long2string(pp->getSequenceNumber());
        case FIELD_fragmentIndex: return long2string(pp->getFragmentIndex());
        case FIELD_fragmentCount: return long2string(pp->getFragmentCount());
        case FIELD_frameSize: return long2string(pp->getFrameSize());
        case FIELD_payloadSize: return long2string(pp->getPayloadSize());
        case FIELD_frameCaptureTime: return simtime2string(pp->getFrameCaptureTime());
        case FIELD_sendTime: return simtime2string(pp->getSendTime());
        default: return "";
    }
}

void VideoPacketDescriptor::setFieldValueAsString(omnetpp::any_ptr object, int field, int i, const char *value) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount()){
            base->setFieldValueAsString(object, field, i, value);
            return;
        }
        field -= base->getFieldCount();
    }
    VideoPacket *pp = omnetpp::fromAnyPtr<VideoPacket>(object); (void)pp;
    switch (field) {
        case FIELD_cameraId: pp->setCameraId(string2long(value)); break;
        case FIELD_frameId: pp->setFrameId(string2long(value)); break;
        case FIELD_sequenceNumber: pp->setSequenceNumber(string2long(value)); break;
        case FIELD_fragmentIndex: pp->setFragmentIndex(string2long(value)); break;
        case FIELD_fragmentCount: pp->setFragmentCount(string2long(value)); break;
        case FIELD_frameSize: pp->setFrameSize(string2long(value)); break;
        case FIELD_payloadSize: pp->setPayloadSize(string2long(value)); break;
        case FIELD_frameCaptureTime: pp->setFrameCaptureTime(string2simtime(value)); break;
        case FIELD_sendTime: pp->setSendTime(string2simtime(value)); break;
        default: throw omnetpp::cRuntimeError("Cannot set field %d of class 'VideoPacket'", field);
    }
}

omnetpp::cValue VideoPacketDescriptor::getFieldValue(omnetpp::any_ptr object, int field, int i) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldValue(object,field,i);
        field -= base->getFieldCount();
    }
    VideoPacket *pp = omnetpp::fromAnyPtr<VideoPacket>(object); (void)pp;
    switch (field) {
        case FIELD_cameraId: return pp->getCameraId();
        case FIELD_frameId: return pp->getFrameId();
        case FIELD_sequenceNumber: return pp->getSequenceNumber();
        case FIELD_fragmentIndex: return pp->getFragmentIndex();
        case FIELD_fragmentCount: return pp->getFragmentCount();
        case FIELD_frameSize: return pp->getFrameSize();
        case FIELD_payloadSize: return pp->getPayloadSize();
        case FIELD_frameCaptureTime: return pp->getFrameCaptureTime().dbl();
        case FIELD_sendTime: return pp->getSendTime().dbl();
        default: throw omnetpp::cRuntimeError("Cannot return field %d of class 'VideoPacket' as cValue -- field index out of range?", field);
    }
}

void VideoPacketDescriptor::setFieldValue(omnetpp::any_ptr object, int field, int i, const omnetpp::cValue& value) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount()){
            base->setFieldValue(object, field, i, value);
            return;
        }
        field -= base->getFieldCount();
    }
    VideoPacket *pp = omnetpp::fromAnyPtr<VideoPacket>(object); (void)pp;
    switch (field) {
        case FIELD_cameraId: pp->setCameraId(omnetpp::checked_int_cast<int>(value.intValue())); break;
        case FIELD_frameId: pp->setFrameId(omnetpp::checked_int_cast<int>(value.intValue())); break;
        case FIELD_sequenceNumber: pp->setSequenceNumber(omnetpp::checked_int_cast<int>(value.intValue())); break;
        case FIELD_fragmentIndex: pp->setFragmentIndex(omnetpp::checked_int_cast<int>(value.intValue())); break;
        case FIELD_fragmentCount: pp->setFragmentCount(omnetpp::checked_int_cast<int>(value.intValue())); break;
        case FIELD_frameSize: pp->setFrameSize(omnetpp::checked_int_cast<int>(value.intValue())); break;
        case FIELD_payloadSize: pp->setPayloadSize(omnetpp::checked_int_cast<int>(value.intValue())); break;
        case FIELD_frameCaptureTime: pp->setFrameCaptureTime(value.doubleValue()); break;
        case FIELD_sendTime: pp->setSendTime(value.doubleValue()); break;
        default: throw omnetpp::cRuntimeError("Cannot set field %d of class 'VideoPacket'", field);
    }
}

const char *VideoPacketDescriptor::getFieldStructName(int field) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldStructName(field);
        field -= base->getFieldCount();
    }
    switch (field) {
        default: return nullptr;
    };
}

omnetpp::any_ptr VideoPacketDescriptor::getFieldStructValuePointer(omnetpp::any_ptr object, int field, int i) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldStructValuePointer(object, field, i);
        field -= base->getFieldCount();
    }
    VideoPacket *pp = omnetpp::fromAnyPtr<VideoPacket>(object); (void)pp;
    switch (field) {
        default: return omnetpp::any_ptr(nullptr);
    }
}

void VideoPacketDescriptor::setFieldStructValuePointer(omnetpp::any_ptr object, int field, int i, omnetpp::any_ptr ptr) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount()){
            base->setFieldStructValuePointer(object, field, i, ptr);
            return;
        }
        field -= base->getFieldCount();
    }
    VideoPacket *pp = omnetpp::fromAnyPtr<VideoPacket>(object); (void)pp;
    switch (field) {
        default: throw omnetpp::cRuntimeError("Cannot set field %d of class 'VideoPacket'", field);
    }
}

}  // namespace inet

namespace omnetpp {

}  // namespace omnetpp

