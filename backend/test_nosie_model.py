from algorithms.noise_model import create_noise_model

noise_model = create_noise_model()

print("Basis gates:", noise_model.basis_gates)
print("Noisy instructions:", noise_model.noise_instructions)
print("Noise model created successfully!")