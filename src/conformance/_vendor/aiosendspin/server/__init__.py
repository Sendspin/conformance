"""
Sendspin Server implementation to connect to and manage Sendspin Clients.

SendspinServer is the core of the music listening experience, responsible for:
- Managing connected clients
- Orchestrating synchronized grouped playback
"""

__all__ = [
    "WITHHOLD_ROLES_QUERY_PARAM",
    "AudioCodec",
    "AudioFormat",
    "ClientAddedEvent",
    "ClientAvailabilityChangedEvent",
    "ClientConnectedEvent",
    "ClientCredentialMismatchEvent",
    "ClientDisconnectedEvent",
    "ClientEvent",
    "ClientFormatChangedEvent",
    "ClientGroupChangedEvent",
    "ClientLeftGroupEvent",
    "ClientNameChangedEvent",
    "ClientRemovedEvent",
    "ClientRoleEvent",
    "ClientUpdatedEvent",
    "ConnectionSecurity",
    "DisconnectBehaviour",
    "ExternalStreamStartCallback",
    "ExternalStreamStartRequest",
    "FrameDirection",
    "FrameObserver",
    "FramePhase",
    "GroupDeletedEvent",
    "GroupEvent",
    "GroupMemberAddedEvent",
    "GroupMemberRemovedEvent",
    "GroupRoleEvent",
    "GroupStateChangedEvent",
    "MinBufferChangedEvent",
    "MultichannelGroupChangedEvent",
    "NoncomplianceObserver",
    "ObservedFrame",
    "ObservedNoncompliance",
    "OutputDelayChangedEvent",
    "RequiredLeadTimeChangedEvent",
    "SendspinClient",
    "SendspinEvent",
    "SendspinGroup",
    "SendspinServer",
    "SignalState",
    "SourceNameChangedEvent",
    "SourceSignalChangedEvent",
    "SourceStream",
    "SourceStreamEndedEvent",
    "SourceStreamStartedEvent",
    "VolumeChangedEvent",
]

from conformance._vendor.aiosendspin.models.types import AudioCodec, SignalState
from conformance._vendor.aiosendspin.noise.wire import FrameDirection, FramePhase

from .audio import AudioFormat
from .client import ConnectionSecurity, DisconnectBehaviour, SendspinClient
from .connection import (
    WITHHOLD_ROLES_QUERY_PARAM,
    FrameObserver,
    NoncomplianceObserver,
    ObservedFrame,
    ObservedNoncompliance,
)
from .events import (
    ClientAvailabilityChangedEvent,
    ClientEvent,
    ClientGroupChangedEvent,
    ClientLeftGroupEvent,
    ClientNameChangedEvent,
    ClientRoleEvent,
    GroupDeletedEvent,
    GroupEvent,
    GroupMemberAddedEvent,
    GroupMemberRemovedEvent,
    GroupRoleEvent,
    GroupStateChangedEvent,
)
from .group import (
    SendspinGroup,
)
from .roles.player.events import (
    ClientFormatChangedEvent,
    MinBufferChangedEvent,
    MultichannelGroupChangedEvent,
    OutputDelayChangedEvent,
    RequiredLeadTimeChangedEvent,
    VolumeChangedEvent,
)
from .roles.source import (
    SourceNameChangedEvent,
    SourceSignalChangedEvent,
    SourceStream,
    SourceStreamEndedEvent,
    SourceStreamStartedEvent,
)
from .server import (
    ClientAddedEvent,
    ClientConnectedEvent,
    ClientCredentialMismatchEvent,
    ClientDisconnectedEvent,
    ClientRemovedEvent,
    ClientUpdatedEvent,
    ExternalStreamStartCallback,
    ExternalStreamStartRequest,
    SendspinEvent,
    SendspinServer,
)
