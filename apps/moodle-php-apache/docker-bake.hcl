target "docker-metadata-action" {}

variable "APP" {
  default = "moodle-php-apache"
}

variable "VERSION" {
  default = "8.4.29"
}

variable "PHP_SOURCE_SHA256" {
  default = "f9b561a9990affaf48d0bec376a6b8c15c3324db0eac178b2a90a31bd285db47"
}

variable "SOURCE" {
  default = "https://github.com/moodlehq/moodle-php-apache"
}

group "default" {
  targets = ["image-local"]
}

target "image" {
  inherits = ["docker-metadata-action"]
  args = {
    VERSION           = "${VERSION}"
    PHP_SOURCE_SHA256 = "${PHP_SOURCE_SHA256}"
  }
  labels = {
    "org.opencontainers.image.source" = "${SOURCE}"
  }
}

target "image-local" {
  inherits = ["image"]
  output = ["type=docker"]
  tags = ["${APP}:${VERSION}"]
}

target "image-all" {
  inherits = ["image"]
  platforms = ["linux/amd64", "linux/arm64"]
}
