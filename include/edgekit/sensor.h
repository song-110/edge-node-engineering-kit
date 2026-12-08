#ifndef EDGEKIT_SENSOR_H
#define EDGEKIT_SENSOR_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define EDGEKIT_SENSOR_API_VERSION 1u
#define EDGEKIT_SENSOR_ID_MAX 64u
#define EDGEKIT_SENSOR_MODEL_MAX 64u
#define EDGEKIT_SENSOR_UNIT_MAX 16u

typedef enum {
    EDGEKIT_OK = 0,
    EDGEKIT_ERR_PARAM,
    EDGEKIT_ERR_TIMEOUT,
    EDGEKIT_ERR_BUS,
    EDGEKIT_ERR_BUSY,
    EDGEKIT_ERR_NOT_INIT,
    EDGEKIT_ERR_DEVICE_ID,
    EDGEKIT_ERR_RANGE,
    EDGEKIT_ERR_IO,
    EDGEKIT_ERR_UNSUPPORTED,
    EDGEKIT_ERR_STATE
} edgekit_result;

typedef enum {
    EDGEKIT_SAMPLE_INVALID = 0,
    EDGEKIT_SAMPLE_VALID,
    EDGEKIT_SAMPLE_DEGRADED
} edgekit_sample_status;

typedef struct {
    uint64_t timestamp_us;
    double value;
    int32_t raw_value;
    char unit[EDGEKIT_SENSOR_UNIT_MAX];
    uint8_t quality;
    edgekit_sample_status status;
    edgekit_result last_error;
} edgekit_sensor_value;

typedef struct edgekit_sensor edgekit_sensor;

typedef struct {
    edgekit_result (*probe)(edgekit_sensor *sensor);
    edgekit_result (*init)(edgekit_sensor *sensor);
    edgekit_result (*read)(edgekit_sensor *sensor, edgekit_sensor_value *value);
    edgekit_result (*self_test)(edgekit_sensor *sensor);
    edgekit_result (*deinit)(edgekit_sensor *sensor);
} edgekit_sensor_ops;

struct edgekit_sensor {
    char id[EDGEKIT_SENSOR_ID_MAX];
    char model[EDGEKIT_SENSOR_MODEL_MAX];
    uint32_t timeout_ms;
    uint32_t consecutive_errors;
    bool initialized;
    bool online;
    void *context;
    const edgekit_sensor_ops *ops;
};

const char *edgekit_result_name(edgekit_result result);

edgekit_result edgekit_sensor_probe(edgekit_sensor *sensor);
edgekit_result edgekit_sensor_init(edgekit_sensor *sensor);
edgekit_result edgekit_sensor_read(
    edgekit_sensor *sensor,
    edgekit_sensor_value *value
);
edgekit_result edgekit_sensor_self_test(edgekit_sensor *sensor);
edgekit_result edgekit_sensor_deinit(edgekit_sensor *sensor);

#ifdef __cplusplus
}
#endif

#endif
