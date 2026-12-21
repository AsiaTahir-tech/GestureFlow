# GestureFlow

**AI Gesture-Controlled Presentation Assistant** — Operating Systems Lab project, Department of Computer Science, University of Management and Technology.

GestureFlow lets a presenter control slides with hand gestures captured through a webcam
(open palm, swipe right/left, thumbs up, closed fist). Gestures are recognised with
MediaPipe Hands and a scikit-learn classifier.

## OS concepts
- **Multithreading** — separate threads for frame capture, gesture recognition and presentation control
- **Message queues** — recognised gesture events are queued and consumed by the presentation-control thread

## Repository structure
| Folder | Contents |
|---|---|
| `Figma-Design/` | UI screens / design (Login, Dashboard, Presentation Mode, Gesture Settings, …) |
| `SRS/` | Software Requirements Specification (PDF) |

Figma file: _add link here_

## Team
| Name | Roll Number |
|---|---|
| Asia Tahir | F2024266110 |
| Zainab Liaqat | F2024266291 |
| Hamna Rizwan | F2024266956 |

**Instructor:** Sir Husnain Aslam
