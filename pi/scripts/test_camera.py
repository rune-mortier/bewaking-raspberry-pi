from app.camera import start_camera, take_frame, save_snapshot

camera = start_camera()
frame = take_frame(camera)
print("Beeldgrootte:", frame.shape)
print("Opgeslagen als:", save_snapshot(frame, "test"))
camera.stop()